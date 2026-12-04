"""Curated Lichess puzzle themes with friendly names, grouped for the UI."""

from __future__ import annotations

THEME_GROUPS: dict[str, dict[str, str]] = {
    "Tactics": {
        "fork": "Fork",
        "pin": "Pin",
        "skewer": "Skewer",
        "discoveredAttack": "Discovered attack",
        "doubleCheck": "Double check",
        "hangingPiece": "Hanging piece",
        "trappedPiece": "Trapped piece",
        "deflection": "Deflection",
        "attraction": "Attraction",
        "clearance": "Clearance",
        "interference": "Interference",
        "intermezzo": "Intermezzo",
        "xRayAttack": "X-ray attack",
        "capturingDefender": "Capture the defender",
        "sacrifice": "Sacrifice",
        "quietMove": "Quiet move",
        "defensiveMove": "Defensive move",
        "zugzwang": "Zugzwang",
        "exposedKing": "Exposed king",
        "kingsideAttack": "Kingside attack",
        "queensideAttack": "Queenside attack",
        "attackingF2F7": "Attacking f2/f7",
        "advancedPawn": "Advanced pawn",
        "promotion": "Promotion",
        "underPromotion": "Underpromotion",
        "enPassant": "En passant",
    },
    "Checkmates": {
        "mate": "Checkmate (any)",
        "mateIn1": "Mate in 1",
        "mateIn2": "Mate in 2",
        "mateIn3": "Mate in 3",
        "mateIn4": "Mate in 4+",
        "backRankMate": "Back-rank mate",
        "smotheredMate": "Smothered mate",
        "anastasiaMate": "Anastasia's mate",
        "arabianMate": "Arabian mate",
        "bodenMate": "Boden's mate",
        "doubleBishopMate": "Double bishop mate",
        "dovetailMate": "Dovetail mate",
        "hookMate": "Hook mate",
    },
    "Endgames": {
        "endgame": "Endgame (any)",
        "pawnEndgame": "Pawn endgame",
        "rookEndgame": "Rook endgame",
        "bishopEndgame": "Bishop endgame",
        "knightEndgame": "Knight endgame",
        "queenEndgame": "Queen endgame",
        "queenRookEndgame": "Queen & rook endgame",
    },
    "Calculation": {
        "long": "3-move combination",
        "veryLong": "Long combination (4+ moves)",
    },
    "Phase & goal": {
        "opening": "Opening",
        "middlegame": "Middlegame",
        "advantage": "Win an advantage",
        "crushing": "Crushing blow",
        "equality": "Save the game",
    },
}

THEME_NAMES: dict[str, str] = {k: v for group in THEME_GROUPS.values() for k, v in group.items()}
THEME_GROUP: dict[str, str] = {k: g for g, group in THEME_GROUPS.items() for k in group}
