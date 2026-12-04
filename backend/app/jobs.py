"""Background work queue: one worker thread, one dedicated engine.

Jobs: ("analyze", game_id) runs full analysis then mistake extraction;
      ("extract", game_id) only extracts mistakes (backfill for older games).
"""

from __future__ import annotations

import itertools
import json
import logging
import queue
import threading
import time

from . import analysis, db, mistakes
from .engine import batch_engine

log = logging.getLogger("chess_trainer.jobs")

# Priority queue: lower number runs first. Games you just played (0) jump ahead of
# bulk imports (1) and backfill work (2).
_queue: "queue.PriorityQueue[tuple[int, int, tuple[str, str]]]" = queue.PriorityQueue()
_seq = itertools.count()
_progress: dict[str, tuple[int, int]] = {}
_queued: set[tuple[str, str]] = set()
_lock = threading.Lock()
_worker: threading.Thread | None = None
_stop = threading.Event()


def progress(game_id: str) -> tuple[int, int] | None:
    return _progress.get(game_id)


def _put(job: tuple[str, str], priority: int = 1) -> bool:
    with _lock:
        if job in _queued:
            return False
        _queued.add(job)
    _queue.put((priority, next(_seq), job))
    return True


def enqueue(game_id: str, priority: int | None = None) -> bool:
    with db.session() as c:
        c.execute("UPDATE games SET status = 'queued' WHERE id = ?", (game_id,))
    if priority is None:
        priority = 0 if game_id.startswith("local:") else 1
    return _put(("analyze", game_id), priority)


def _analyze(game_id: str) -> None:
    with db.session() as c:
        row = c.execute("SELECT pgn, user_color FROM games WHERE id = ?", (game_id,)).fetchone()
        if row is None:
            return
        c.execute("UPDATE games SET status = 'analyzing' WHERE id = ?", (game_id,))

    def on_progress(done: int, total: int) -> None:
        _progress[game_id] = (done, total)

    try:
        report = analysis.analyze_pgn(row["pgn"], row["user_color"], batch_engine, on_progress)
    except Exception:
        log.exception("analysis failed for %s", game_id)
        with db.session() as c:
            c.execute("UPDATE games SET status = 'error' WHERE id = ?", (game_id,))
        return
    finally:
        _progress.pop(game_id, None)

    acc = report[report["user_color"]]["accuracy"]
    with db.session() as c:
        c.execute("INSERT OR REPLACE INTO game_analysis(game_id, data) VALUES(?, ?)", (game_id, json.dumps(report)))
        c.execute(
            "UPDATE games SET status = 'done', accuracy = ?, mistakes_extracted = 0 WHERE id = ?", (acc, game_id)
        )
    _extract(game_id)


def _extract(game_id: str) -> None:
    try:
        n = mistakes.extract(game_id, batch_engine)
        log.info("extracted %d mistake puzzles from %s", n, game_id)
    except Exception:
        log.exception("mistake extraction failed for %s", game_id)


def _loop() -> None:
    while not _stop.is_set():
        try:
            _, _, job = _queue.get(timeout=0.5)
        except queue.Empty:
            continue
        kind, game_id = job
        started = time.time()
        log.info("start %s %s", kind, game_id)
        try:
            if kind == "analyze":
                _analyze(game_id)
            elif kind == "extract":
                _extract(game_id)
        except Exception:
            log.exception("job %s failed", job)
        finally:
            log.info("done %s %s in %.1fs", kind, game_id, time.time() - started)
            with _lock:
                _queued.discard(job)
            _queue.task_done()


def start() -> None:
    global _worker
    batch_engine.start()
    _stop.clear()
    _worker = threading.Thread(target=_loop, name="analysis-worker", daemon=True)
    _worker.start()
    with db.session() as c:
        pending = [r["id"] for r in c.execute(
            "SELECT id FROM games WHERE status IN ('queued', 'analyzing') ORDER BY played_at DESC"
        )]
        backfill = [r["id"] for r in c.execute(
            "SELECT id FROM games WHERE status = 'done' AND mistakes_extracted = 0 ORDER BY played_at DESC"
        )]
    for gid in pending:
        enqueue(gid)
    for gid in backfill:
        _put(("extract", gid), 2)


def stop() -> None:
    _stop.set()
    if _worker:
        _worker.join(timeout=5)
    batch_engine.stop()
