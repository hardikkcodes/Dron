"""Download and import the Lichess opening-names dataset (CC0).

Usage (from backend/):  .venv\\Scripts\\python -m scripts.import_openings
"""

from __future__ import annotations

import csv
import io
import sys

import chess
import chess.pgn
import httpx

from app import config, db

BASE = "https://raw.githubusercontent.com/lichess-org/chess-openings/master/{}.tsv"


def epd_of(board: chess.Board) -> str:
    """Position key without move counters (so transpositions match)."""
    return board.epd()


def main() -> int:
    db.init()
    rows: list[tuple] = []
    with httpx.Client(headers={"User-Agent": config.HTTP_USER_AGENT}, timeout=120, follow_redirects=True) as client:
        for part in "abcde":
            print(f"Downloading {part}.tsv ...", flush=True)
            r = client.get(BASE.format(part))
            r.raise_for_status()
            for rec in csv.DictReader(io.StringIO(r.text), delimiter="\t"):
                game = chess.pgn.read_game(io.StringIO(rec["pgn"]))
                if game is None:
                    continue
                board = game.board()
                ucis = []
                for mv in game.mainline_moves():
                    ucis.append(mv.uci())
                    board.push(mv)
                rows.append((epd_of(board), rec["eco"], rec["name"], rec["pgn"], " ".join(ucis), len(ucis)))

    with db.session() as c:
        c.execute("DELETE FROM openings")
        c.executemany("INSERT INTO openings(epd, eco, name, pgn, uci, ply) VALUES (?,?,?,?,?,?)", rows)
    db.set_setting("openings_imported", str(len(rows)))
    print(f"Imported {len(rows)} named openings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
