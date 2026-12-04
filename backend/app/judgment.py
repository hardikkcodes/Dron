"""'Trade or keep?' quizzes generated from your own games, answered by Stockfish.

We look for positions in your games where you could trade (queen for queen, rook for rook, or
minor piece for minor piece) and ask the engine whether trading was as good as the best move.
Only clear-cut cases become quizzes, so the answer is always reliable.
"""

from __future__ import annotations

import json
import random
import sqlite3

import chess

from . import coach_voice, db
from .analysis import cp_of, win_pct
from .engine import engine

KINDS = {"queen": {chess.QUEEN}, "rook": {chess.ROOK}, "minor": {chess.KNIGHT, chess.BISHOP}}
VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
GOOD_MARGIN = 2.0   # trade within 2% win-chance of best -> "trade"
BAD_MARGIN = 8.0    # trade loses >= 8% vs best           -> "keep"

SCHEMA = """
CREATE TABLE IF NOT EXISTS judgment_quiz (
    id        TEXT PRIMARY KEY,               -- game_id#ply#uci
    kind      TEXT NOT NULL,
    game_id   TEXT NOT NULL,
    fen       TEXT NOT NULL,
    trade_uci TEXT NOT NULL,
    trade_san TEXT NOT NULL,
    best_san  TEXT NOT NULL,
    best_line TEXT,
    answer    TEXT NOT NULL,                  -- trade | keep
    drop_pct  REAL NOT NULL,
    material  INTEGER NOT NULL,               -- your material balance before the trade
    phase     TEXT,
    answered  INTEGER NOT NULL DEFAULT 0,
    correct   INTEGER
);
"""


@db.schema_once
def _schema(c: sqlite3.Connection) -> None:
    c.executescript(SCHEMA)


def _balance(b: chess.Board, color: bool) -> int:
    return sum(VALUES[p.piece_type] * (1 if p.color == color else -1) for p in b.piece_map().values())


def _candidates(kind: str, limit_games: int = 120):
    want = KINDS[kind]
    with db.session() as c:
        rows = c.execute(
            "SELECT g.id, a.created_at FROM games g JOIN game_analysis a ON a.game_id = g.id ORDER BY RANDOM() LIMIT ?",
            (limit_games,),
        ).fetchall()
        reps = [(r, db.report(c, r["id"], r["created_at"])) for r in rows]
    for r, rep in reps:
        if rep is None:
            continue
        user = rep["user_color"]
        moves = rep["moves"]
        for i, m in enumerate(moves):
            if m["color"] != user or m["phase"] == "opening":
                continue
            b = chess.Board(m["fen_before"])
            for mv in b.legal_moves:
                p, t = b.piece_at(mv.from_square), b.piece_at(mv.to_square)
                if not p or not t or p.piece_type not in want or t.piece_type not in want:
                    continue
                after = b.copy()
                after.push(mv)
                if not after.is_attacked_by(after.turn, mv.to_square):
                    continue  # not a trade, just winning material
                prev_win = moves[i - 1]["win_after"] if i > 0 else 50.0
                yield r["id"], m, b, mv, prev_win, user


def generate(kind: str, want: int = 6) -> int:
    """Evaluate fresh candidates until `want` clear-cut quizzes exist (or candidates run out)."""
    made = 0
    seen = 0
    with db.session() as c:
        _schema(c)
        have = {x[0] for x in c.execute("SELECT id FROM judgment_quiz")}
    for game_id, m, b, mv, prev_win, user in _candidates(kind):
        qid = f"{game_id}#{m['ply']}#{mv.uci()}"
        if qid in have:
            continue
        seen += 1
        if seen > 60 or made >= want:
            break
        me = chess.WHITE if user == "white" else chess.BLACK
        best_win = prev_win if user == "white" else 100 - prev_win
        after = b.copy()
        after.push(mv)
        info = engine.raw(after, 14, max_time=0.6)
        w = win_pct(cp_of(info["score"]))
        trade_win = w if me == chess.WHITE else 100 - w
        drop = best_win - trade_win
        if drop <= GOOD_MARGIN:
            answer = "trade"
        elif drop >= BAD_MARGIN:
            answer = "keep"
        else:
            continue
        best_san = m["best_san"] or "—"
        with db.session() as c:
            c.execute(
                """INSERT OR IGNORE INTO judgment_quiz
                   (id, kind, game_id, fen, trade_uci, trade_san, best_san, best_line, answer, drop_pct, material, phase)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (qid, kind, game_id, b.fen(), mv.uci(), b.san(mv), best_san, m["best_pv"], answer,
                 round(drop, 1), _balance(b, me), m["phase"]),
            )
        made += 1
    return made


def quizzes(kind: str, count: int) -> list[dict]:
    with db.session() as c:
        _schema(c)
        rows = c.execute("SELECT * FROM judgment_quiz WHERE kind = ? AND answered = 0", (kind,)).fetchall()
    if len(rows) < count:
        generate(kind, count - len(rows) + 2)
        with db.session() as c:
            rows = c.execute("SELECT * FROM judgment_quiz WHERE kind = ? AND answered = 0", (kind,)).fetchall()
    rows = list(rows)
    random.shuffle(rows)
    # Prefer a mix of both answers.
    trades = [r for r in rows if r["answer"] == "trade"]
    keeps = [r for r in rows if r["answer"] == "keep"]
    mix = []
    while len(mix) < count and (trades or keeps):
        if trades:
            mix.append(trades.pop())
        if keeps and len(mix) < count:
            mix.append(keeps.pop())
    return [{"id": r["id"], "fen": r["fen"], "trade_uci": r["trade_uci"], "trade_san": r["trade_san"],
             "phase": r["phase"], "material": r["material"],
             "orientation": "white" if chess.Board(r["fen"]).turn == chess.WHITE else "black"} for r in mix]


def answer(qid: str, choice: str) -> dict:
    with db.session() as c:
        _schema(c)
        r = c.execute("SELECT * FROM judgment_quiz WHERE id = ?", (qid,)).fetchone()
        if r is None:
            raise KeyError(qid)
        correct = choice == r["answer"]
        c.execute("UPDATE judgment_quiz SET answered = 1, correct = ? WHERE id = ?", (int(correct), qid))
    mat = r["material"]
    situation = ("you were ahead in material" if mat > 0 else "you were behind in material" if mat < 0
                 else "material was equal")
    if r["answer"] == "trade":
        fallback = (f"Trading with {r['trade_san']} was right: it was as good as the engine's best move, and {situation}"
                    + (" — trades help the side that's ahead." if mat > 0 else "."))
        facts = (f"Trade move {r['trade_san']} was about as good as the best move ({r['best_san']}). Context: {situation}; "
                 f"phase: {r['phase']}.")
    else:
        fallback = (f"Keeping pieces was better: {r['trade_san']} gives up about {r['drop_pct']:.0f}% of your winning chances. "
                    f"{r['best_san']} was stronger ({r['best_line']}). Here {situation}.")
        facts = (f"The trade {r['trade_san']} loses about {r['drop_pct']:.0f}% winning chances compared with the best move "
                 f"{r['best_san']} (line: {r['best_line']}). Context: {situation}; phase: {r['phase']}.")
    voice = coach_voice.generate(
        facts + "\nIn 2 sentences, explain to the student why trading was or wasn't right here, using only these facts "
                "and general principles about trades (ahead -> trade, attacking -> keep, etc.).",
        fallback, cache_key=f"judg:{qid}", max_tokens=140)
    return {"correct": correct, "answer": r["answer"], "best_san": r["best_san"], "best_line": r["best_line"], **voice}
