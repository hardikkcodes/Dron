"""Download and import the Lichess puzzle database (CC0) into the local SQLite DB.

By default the puzzles come from Lichess' own Hugging Face mirror, which is much
faster than the database server for many connections (~900 MB of Parquet). If the
mirror cannot be reached, the official CSV.Zst download is used instead. Both
contain the same data; the mirror is refreshed monthly.

Usage (from backend/):
    .venv/bin/python -m scripts.import_puzzles                    # mirror, official fallback
    .venv/bin/python -m scripts.import_puzzles --source official  # always use database.lichess.org
    .venv/bin/python -m scripts.import_puzzles --file puzzles.parquet
    .venv/bin/python -m scripts.import_puzzles --file puzzles.csv.zst

Filters out low-quality puzzles (low popularity / few plays) to keep the DB lean.
Safe to re-run: existing puzzles are replaced, and interrupted downloads resume.
"""

from __future__ import annotations

import argparse
import csv
import io
import sqlite3
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Iterable, Sequence

import httpx
import zstandard

from app import config, db

URL = "https://database.lichess.org/lichess_db_puzzle.csv.zst"
HF_DATASET = "Lichess/chess-puzzles"
HF_API = f"https://huggingface.co/api/datasets/{HF_DATASET}/tree/main"
HF_RESOLVE = f"https://huggingface.co/datasets/{HF_DATASET}/resolve/main"
BATCH = 20_000

PUZZLE_COLUMNS = [
    "PuzzleId", "GameId", "FEN", "Moves", "Rating", "RatingDeviation",
    "Popularity", "NbPlays", "Themes", "OpeningTags",
]


# ------------------------------------------------------------------ download

def _download(url: str, dest: Path, expected: int = 0) -> None:
    """Download url -> dest, resuming an interrupted .part file when possible."""
    tmp = dest.with_name(dest.name + ".part")
    if expected and tmp.exists() and tmp.stat().st_size == expected:
        tmp.replace(dest)
        return

    pos = tmp.stat().st_size if tmp.exists() else 0
    if expected and pos > expected:
        tmp.unlink()
        pos = 0

    headers = {"User-Agent": config.HTTP_USER_AGENT}
    if pos:
        headers["Range"] = f"bytes={pos}-"

    with httpx.stream("GET", url, headers=headers, timeout=60, follow_redirects=True) as r:
        if pos and r.status_code == 206:
            mode = "ab"
            total = pos + int(r.headers.get("content-length", 0) or 0)
        elif r.status_code == 200:
            if pos:
                print(f"  {dest.name}: server ignored resume; starting over", flush=True)
            pos = 0
            mode = "wb"
            total = int(r.headers.get("content-length", 0) or 0)
        else:
            r.raise_for_status()
            return  # not reached

        done = pos
        last = 0.0
        with open(tmp, mode) as f:
            for chunk in r.iter_bytes(1 << 20):
                f.write(chunk)
                done += len(chunk)
                now = time.time()
                if now - last > 2:
                    pct = f"{done / total:.0%}" if total else f"{done >> 20} MB"
                    print(f"  {dest.name}: {pct}", flush=True)
                    last = now

    size = tmp.stat().st_size
    if expected and size != expected:
        raise RuntimeError(f"{dest.name}: expected {expected:,} bytes, got {size:,}")
    tmp.replace(dest)


def _download_retry(url: str, dest: Path, expected: int = 0, attempts: int = 3) -> None:
    for attempt in range(1, attempts + 1):
        try:
            _download(url, dest, expected)
            return
        except Exception as exc:
            if attempt == attempts:
                raise
            print(f"  {dest.name}: {exc}; retrying ({attempt}/{attempts})...", flush=True)
            time.sleep(2 * attempt)


def download(dest: Path) -> None:
    """Download the official CSV.Zst archive."""
    print(f"Downloading {URL} -> {dest}")
    _download_retry(URL, dest)


# ---------------------------------------------------------- Hugging Face mirror

def hf_shards() -> list[tuple[str, int]]:
    """The mirror's parquet files, as (download url, size) pairs."""
    with httpx.Client(timeout=60, follow_redirects=True,
                      headers={"User-Agent": config.HTTP_USER_AGENT}) as c:
        r = c.get(HF_API, params={"recursive": "true", "expand": "false"})
        r.raise_for_status()
        tree = r.json()
    shards = sorted(
        (f"{HF_RESOLVE}/{e['path']}", int(e.get("size") or 0))
        for e in tree
        if e.get("type") == "file" and str(e.get("path", "")).endswith(".parquet")
    )
    if not shards:
        raise RuntimeError("the Lichess mirror returned no parquet files")
    return shards


def download_hf(dest_dir: Path, connections: int = 3) -> list[Path]:
    """Download (in parallel) the parquet shards. Already complete shards are reused."""
    shards = hf_shards()
    dest_dir.mkdir(parents=True, exist_ok=True)

    paths: list[Path] = []
    jobs: list[tuple[str, Path, int]] = []
    for url, size in shards:
        path = dest_dir / url.rsplit("/", 1)[-1]
        paths.append(path)
        if path.exists() and (not size or path.stat().st_size == size):
            continue
        jobs.append((url, path, size))

    if jobs:
        print(f"Downloading {len(jobs)} parquet shard(s) from the Lichess mirror on Hugging Face")
        with ThreadPoolExecutor(max_workers=max(1, min(connections, len(jobs)))) as pool:
            futures = [pool.submit(_download_retry, url, path, size) for url, path, size in jobs]
            for fut in as_completed(futures):
                fut.result()
        print("  download complete", flush=True)
    else:
        print("  parquet shards already downloaded")

    missing = [p.name for p in paths if not p.exists()]
    if missing:
        raise RuntimeError(f"download did not produce: {', '.join(missing)}")
    return paths


def _pyarrow():
    try:
        import pyarrow.compute as pc
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - setup installs it
        raise RuntimeError("the fast mirror needs pyarrow (pip install pyarrow)") from exc
    return pc, pq


def _as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return value.split()
    return list(value)


# --------------------------------------------------------------- bulk import

class _Bulk:
    """Shared batched inserts, index rebuild and completion marker."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.puzzles: list[tuple] = []
        self.themes: list[tuple] = []
        self.kept = 0
        self.seen = 0
        self.start = time.time()

    def add(self, puzzle: tuple, themes: Iterable[tuple]) -> None:
        self.puzzles.append(puzzle)
        self.themes.extend(themes)
        self.kept += 1
        if len(self.puzzles) >= BATCH:
            self.flush()

    def flush(self) -> None:
        if not self.puzzles:
            return
        self.conn.executemany(
            "INSERT OR REPLACE INTO puzzles VALUES (?,?,?,?,?,?,?,?,?,?)", self.puzzles)
        self.conn.executemany(
            "INSERT OR IGNORE INTO puzzle_themes VALUES (?,?,?)", self.themes)
        self.conn.commit()
        self.puzzles.clear()
        self.themes.clear()
        print(f"  {self.kept:,} kept / {self.seen:,} read  ({time.time() - self.start:.0f}s)",
              flush=True)

    def finish(self) -> None:
        if not self.kept:
            raise RuntimeError("no puzzles matched the filters")
        self.flush()
        print("Rebuilding index...")
        self.conn.execute("CREATE INDEX IF NOT EXISTS puzzles_rating ON puzzles(rating)")
        self.conn.execute("ANALYZE")
        self.conn.commit()
        self.conn.close()
        db.set_setting("puzzles_imported_at", str(int(time.time())))
        print(f"Done: {self.kept:,} puzzles imported out of {self.seen:,} "
              f"in {time.time() - self.start:.0f}s -> {config.DB_PATH}")


def _open_bulk() -> _Bulk:
    db.init()
    conn = db.connect()
    conn.execute("PRAGMA synchronous=OFF")
    # Drop the secondary index during bulk load; rebuild after.
    conn.execute("DROP INDEX IF EXISTS puzzles_rating")
    return _Bulk(conn)


# ------------------------------------------------------------------ CSV input

def rows(path: Path, partial: bool = False):
    """Yield CSV rows. With partial=True, a truncated (still-downloading) file is OK."""
    with open(path, "rb") as fh:
        reader = zstandard.ZstdDecompressor().stream_reader(fh)
        text = io.TextIOWrapper(reader, encoding="utf-8", newline="")
        it = csv.DictReader(text)
        while True:
            try:
                row = next(it)
            except StopIteration:
                return
            except (zstandard.ZstdError, UnicodeDecodeError, csv.Error):
                if partial:
                    return
                raise
            if partial and None in row.values():
                return  # last row cut off mid-line
            yield row


def import_file(path: Path, min_popularity: int, min_plays: int, partial: bool = False) -> None:
    bulk = _open_bulk()
    for r in rows(path, partial):
        bulk.seen += 1
        try:
            pop, plays = int(r["Popularity"]), int(r["NbPlays"])
            int(r["Rating"]), int(r["RatingDeviation"])
        except (TypeError, ValueError):
            if partial:
                break
            raise
        if pop < min_popularity or plays < min_plays:
            continue
        rating = int(r["Rating"])
        bulk.add(
            (
                r["PuzzleId"], r["FEN"], r["Moves"], rating, int(r["RatingDeviation"]),
                pop, plays, r["Themes"], r["GameUrl"], r.get("OpeningTags", ""),
            ),
            [(t, rating, r["PuzzleId"]) for t in r["Themes"].split()],
        )
    bulk.finish()


# -------------------------------------------------------------- parquet input

def import_parquet(paths: Sequence[Path], min_popularity: int, min_plays: int) -> None:
    pc, pq = _pyarrow()
    bulk = _open_bulk()

    for path in paths:
        print(f"Reading {path.name}...", flush=True)
        pf = pq.ParquetFile(path)
        for batch in pf.iter_batches(batch_size=100_000, columns=PUZZLE_COLUMNS):
            bulk.seen += batch.num_rows
            mask = pc.and_(
                pc.greater_equal(batch.column("Popularity"), min_popularity),
                pc.greater_equal(batch.column("NbPlays"), min_plays),
            )
            batch = batch.filter(mask)
            if batch.num_rows == 0:
                continue

            data = {name: batch.column(name).to_pylist() for name in PUZZLE_COLUMNS}
            for i in range(batch.num_rows):
                pid = data["PuzzleId"][i]
                if not pid:
                    continue
                rating = int(data["Rating"][i] or 0)
                themes = _as_list(data["Themes"][i])
                openings = _as_list(data["OpeningTags"][i])
                game_id = data["GameId"][i] or ""
                bulk.add(
                    (
                        pid, data["FEN"][i], data["Moves"][i], rating,
                        int(data["RatingDeviation"][i] or 0),
                        int(data["Popularity"][i] or 0), int(data["NbPlays"][i] or 0),
                        " ".join(themes),
                        f"https://lichess.org/game/{game_id}" if game_id else "",
                        " ".join(openings),
                    ),
                    [(t, rating, pid) for t in themes],
                )
    bulk.finish()


# ---------------------------------------------------------------------- main

def _run_hf(a: argparse.Namespace) -> None:
    _pyarrow()  # fail before downloading 900 MB if the dependency is missing
    shard_dir = config.DATA_DIR / "lichess_puzzles"
    files = download_hf(shard_dir, a.connections)
    import_parquet(files, a.min_popularity, a.min_plays)
    if not a.keep_download:
        for f in files:
            f.unlink(missing_ok=True)
        try:
            shard_dir.rmdir()
        except OSError:
            pass


def _run_official(a: argparse.Namespace) -> None:
    path = config.DATA_DIR / "lichess_db_puzzle.csv.zst"
    if not path.exists():
        download(path)
    import_file(path, a.min_popularity, a.min_plays)
    if not a.keep_download:
        path.unlink(missing_ok=True)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--file", type=Path,
                   help="local lichess puzzle file (.csv.zst or .parquet); skips download")
    p.add_argument("--source", choices=("auto", "hf", "official"), default="auto",
                   help="auto (default): fast Lichess mirror, falling back to the official CSV")
    p.add_argument("--connections", type=int, default=3,
                   help="parallel downloads from the mirror (default 3)")
    p.add_argument("--min-popularity", type=int, default=50)
    p.add_argument("--min-plays", type=int, default=100)
    p.add_argument("--keep-download", action="store_true")
    p.add_argument("--partial", action="store_true",
                   help="import whatever part of --file is readable (CSV only, for testing)")
    a = p.parse_args()

    if a.connections < 1:
        p.error("--connections must be at least 1")

    if a.partial:
        if a.file is None:
            p.error("--partial needs --file")
        if a.file.suffix.lower() == ".parquet":
            p.error("--partial only works with the CSV download")
        import_file(a.file, a.min_popularity, a.min_plays, partial=True)
        return

    if a.file is not None:
        if a.file.suffix.lower() == ".parquet":
            import_parquet([a.file], a.min_popularity, a.min_plays)
        else:
            import_file(a.file, a.min_popularity, a.min_plays)
        return

    if a.source == "official":
        _run_official(a)
    elif a.source == "hf":
        _run_hf(a)
    else:
        try:
            _run_hf(a)
        except Exception as exc:
            print(f"\nFast mirror failed ({exc}).", file=sys.stderr)
            print("Falling back to the official Lichess CSV (this may be slow)...", file=sys.stderr)
            _run_official(a)


if __name__ == "__main__":
    sys.exit(main())
