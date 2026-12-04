"""Endgame curriculum. Every position is checked against the 7-piece tablebase
(scripts/validate_endgames.py), so "win" / "draw" goals are guaranteed correct.

goal: "win" or "draw" for the side to move (that's you).
finish: "mate" (play until checkmate), "promote" (success once you queen and are still winning),
        "hold" (draw goal: survive `hold_moves` moves without spoiling it).
"""

from __future__ import annotations

CHAPTERS = [
    ("mates", "Checkmate basics", "The mates every player must deliver without thinking."),
    ("pawns", "King & pawn", "Opposition, key squares and the fortresses that decide most endgames."),
    ("rooks", "Rook endings", "The most common endgames of all — Lucena and Philidor are must-knows."),
    ("queens", "Queen endings", "Beat a far-advanced pawn with the queen."),
    ("minors", "Minor pieces", "Wrong bishops and other drawing tricks."),
]

LESSONS: list[dict] = [
    # ------------------------------------------------------------- mates
    {
        "id": "kq_k", "chapter": "mates", "title": "Queen mate",
        "fen": "8/8/8/4k3/8/8/8/4K2Q w - - 0 1", "goal": "win", "finish": "mate",
        "tips": [
            "Use the queen a knight's move away from the enemy king to shrink its box.",
            "When the king is on the edge, bring your own king up to help.",
            "Watch out for stalemate — always leave the king a square until the final blow.",
        ],
    },
    {
        "id": "kr_k", "chapter": "mates", "title": "Rook mate",
        "fen": "8/8/8/4k3/8/8/8/R3K3 w - - 0 1", "goal": "win", "finish": "mate",
        "tips": [
            "Cut the king off along a rank or file with the rook.",
            "Bring your king to face the enemy king (opposition), then check along the edge.",
            "If the enemy king attacks your rook, move it far away along the same line.",
        ],
    },
    {
        "id": "kbb_k", "chapter": "mates", "title": "Two-bishop mate",
        "fen": "8/8/8/4k3/8/8/8/2B1KB2 w - - 0 1", "goal": "win", "finish": "mate",
        "tips": [
            "Place the bishops side by side — together they form a wall the king can't cross.",
            "Push the king to a corner; your own king takes away the squares the bishops can't.",
        ],
    },
    {
        "id": "kbn_k", "chapter": "mates", "title": "Bishop + knight mate",
        "fen": "8/8/8/4k3/8/8/8/1N2KB2 w - - 0 1", "goal": "win", "finish": "mate",
        "tips": [
            "Mate is only possible in a corner of your bishop's color.",
            "Drive the king to the edge first, then use the 'W manoeuvre' with the knight to herd it.",
            "This one is hard — take your time, the tablebase will tell you when a move slips.",
        ],
    },
    # ------------------------------------------------------------- pawns
    {
        "id": "kp_front", "chapter": "pawns", "title": "King in front of the pawn",
        "fen": "4k3/8/4K3/4P3/8/8/8/8 w - - 0 1", "goal": "win", "finish": "promote",
        "tips": [
            "With your king on the 6th rank in front of the pawn, you win no matter who moves.",
            "Keep the opposition: when the enemy king steps aside, step forward diagonally.",
        ],
    },
    {
        "id": "kp_opposition", "chapter": "pawns", "title": "Win the opposition",
        "fen": "8/8/3k4/8/3K4/8/3P4/8 w - - 0 1", "goal": "win", "finish": "promote",
        "tips": [
            "Lead with the king, not the pawn.",
            "A spare pawn move lets you hand the move to your opponent and win the opposition.",
        ],
    },
    {
        "id": "kp_defend", "chapter": "pawns", "title": "Defend: block the pawn",
        "fen": "4k3/8/8/8/8/8/4P3/4K3 b - - 0 1", "goal": "draw", "finish": "hold", "hold_moves": 14,
        "tips": [
            "Stay in front of the pawn.",
            "When the enemy king comes in front of its pawn, take the opposition (face it with one square between).",
            "When pushed back to the 8th rank, retreat straight back — not to the side.",
        ],
    },
    {
        "id": "kp_rook_pawn", "chapter": "pawns", "title": "Rook-pawn fortress",
        "fen": "k7/8/8/P1K5/8/8/8/8 b - - 0 1", "goal": "draw", "finish": "hold", "hold_moves": 10,
        "tips": [
            "A king in the corner in front of a rook pawn can never be driven out.",
            "Just shuffle — and enjoy the stalemate tricks.",
        ],
    },
    # ------------------------------------------------------------- rooks
    {
        "id": "lucena", "chapter": "rooks", "title": "Lucena: build a bridge",
        "fen": "1K1k4/1P6/8/8/8/8/r7/2R5 w - - 0 1", "goal": "win", "finish": "promote",
        "tips": [
            "First cut the enemy king off with a check from the side.",
            "Bring your rook to the 4th rank — it will block the checks later (the 'bridge').",
            "Then walk your king out and interpose the rook when the checks run out.",
        ],
    },
    {
        "id": "philidor", "chapter": "rooks", "title": "Philidor defense",
        "fen": "4k3/8/8/4PK2/8/8/7R/r7 b - - 0 1", "goal": "draw", "finish": "hold", "hold_moves": 14,
        "tips": [
            "Put your rook on your 3rd rank (the 6th from White's side) so the enemy king can't advance.",
            "Once the pawn steps forward, swing the rook back and check from behind.",
        ],
    },
    {
        "id": "rook_vs_pawn", "chapter": "rooks", "title": "Rook vs advanced pawn",
        "fen": "8/8/8/8/1k6/8/1p6/4K2R w - - 0 1", "goal": "win", "finish": "mate",
        "tips": [
            "Stop the pawn first; win it with king and rook together.",
            "Then it's a plain rook mate.",
        ],
    },
    # ------------------------------------------------------------- queens
    {
        "id": "q_vs_p", "chapter": "queens", "title": "Queen vs pawn on the 7th",
        "fen": "8/8/8/8/8/8/3pk3/K5Q1 w - - 0 1", "goal": "win", "finish": "mate",
        "tips": [
            "Check and pin to force the king in front of its own pawn.",
            "Each time the king blocks the pawn, use the free tempo to bring your king one step closer.",
        ],
    },
    # ------------------------------------------------------------- minors
    {
        "id": "wrong_bishop", "chapter": "minors", "title": "Wrong bishop: hold the draw",
        "fen": "7k/8/6K1/7P/8/8/8/3B4 b - - 0 1", "goal": "draw", "finish": "hold", "hold_moves": 10,
        "tips": [
            "The bishop can't control the promotion square — the corner is your fortress.",
            "Shuffle between h8 and g8; never leave the corner.",
        ],
    },
]

LESSON_BY_ID = {lesson["id"]: lesson for lesson in LESSONS}
