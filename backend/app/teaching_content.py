"""Learn-step content for tactics units: short idea cards with check questions, then worked examples.

Cards are hand-written. Worked examples are real Lichess puzzle positions (CC0) picked at runtime and
narrated move by move by `narrate()` from the position itself, so the description always matches the board.
`python -m scripts.validate_teaching` checks every card and quiz.
"""

from __future__ import annotations

import random

import chess

from . import db

# card: {title, text, quiz?: {q, options, answer (index), explain}}
LEARN: dict[str, dict] = {
    "l1_safety": {
        "intro": "Most games at club level are not lost to deep strategy. They are lost to a piece left hanging. "
                 "This unit builds one habit: a three-second safety check before every move.",
        "cards": [
            {"title": "What 'loose' means",
             "text": "A piece is **loose** when it is attacked and either has **no defender**, or is attacked by a "
                     "**cheaper** piece (a knight attacked by a pawn is in danger even if it's defended). Kings and "
                     "pawns aside, every loose piece is either a chance for you or a problem for you."},
            {"title": "The three-second safety check",
             "text": "Before every move, ask: **1.** What did their last move attack? **2.** Which of my pieces are "
                     "loose — and will my move leave one loose? **3.** Checks, captures, threats: for **both** sides. "
                     "It takes three seconds and saves whole games.",
             "quiz": {"q": "Your knight is attacked by a pawn and defended by your bishop. Is it safe?",
                      "options": ["Yes — it's defended", "No — the pawn is cheaper than the knight", "Only if it's my move"],
                      "answer": 1,
                      "explain": "Pawn takes knight, bishop takes pawn: you lose 3 points for 1. A cheaper attacker makes a defended piece loose."}},
            {"title": "Look at their pieces too",
             "text": "The same scan finds free material for you. Count each enemy piece's attackers and defenders. "
                     "If you attack it more times than it's defended — or with a cheaper piece — it's yours.",
             "quiz": {"q": "An enemy rook is attacked by your knight and defended by their queen. Should you take?",
                      "options": ["No — it's defended", "Yes — knight (3) for rook (5) is a good trade", "Only with check"],
                      "answer": 1,
                      "explain": "Even if the queen recaptures, you gave 3 and won 5."}},
            {"title": "Moves that make pieces loose",
             "text": "Pieces become loose when a defender moves away. Before moving a piece, ask: **what was it "
                     "defending?** The most common way to hang a piece is to move its only defender."},
        ],
        "examples": {"kind": "spot", "count": 3},
    },
    "f_hanging": {
        "intro": "Free pieces are the most common tactic in real games. Take them — and never leave yours.",
        "cards": [
            {"title": "Count attackers and defenders",
             "text": "Before capturing, count: how many of your pieces attack the target, and how many defend it? "
                     "Capture with the **cheapest** attacker first. If you attack more times than it's defended, "
                     "you win it."},
            {"title": "Is it really free?",
             "text": "Before grabbing material, check their answer: does taking walk into a **check**, a **fork**, or "
                     "leave your own piece loose? A piece offered for free can be bait.",
             "quiz": {"q": "You can win a pawn, but your queen ends up where a knight can fork it with your king. What do you do?",
                      "options": ["Take — a pawn is a pawn", "Check their knight fork first and skip the pawn if it works",
                                  "Take, then hope"],
                      "answer": 1, "explain": "One extra second of checking saves the queen."}},
            {"title": "The two-move version",
             "text": "Sometimes the piece becomes free after one forcing move: a check that moves the defender, or a "
                     "capture that removes it. Look for **check → capture** sequences."},
        ],
        "examples": {"kind": "puzzle", "themes": ["hangingPiece"], "count": 3},
    },
    "f_fork": {
        "intro": "A fork is one piece attacking two targets at once. Your opponent can only save one.",
        "cards": [
            {"title": "Knights fork best",
             "text": "A knight's attack can't be blocked, and it attacks pieces of any value. The classic is the "
                     "**royal fork**: check the king and hit the queen together.",
             "quiz": {"q": "Why are knight forks so strong?",
                      "options": ["Knights move far", "Their attacks can't be blocked and they're cheap",
                                  "They can move twice"],
                      "answer": 1, "explain": "Nothing can be put in the way, and losing a knight for a queen or rook is a great deal."}},
            {"title": "Pawns and queens fork too",
             "text": "A pawn attacking two pieces wins one of them almost every time. The queen forks with "
                     "**check + attack**: one target is the king, so the other piece falls."},
            {"title": "How to find a fork",
             "text": "Find two targets that are loose or more valuable than your forking piece (the king counts). "
                     "Then look for a square that attacks both — and check it's safe or worth the risk."},
            {"title": "How to avoid being forked",
             "text": "Keep your pieces defended, and watch the squares where an enemy knight could hit king + queen. "
                     "If their knight is two jumps from such a square, act now."},
        ],
        "examples": {"kind": "puzzle", "themes": ["fork"], "count": 3},
    },
    "f_mate1": {
        "intro": "Mate in one is the most important pattern to never miss — for you, and against you.",
        "cards": [
            {"title": "Checks first, always",
             "text": "List **every check** you have, even ones that look silly. For each, ask: can the king move, "
                     "can the check be blocked, can the checker be captured? If all three are no — it's mate."},
            {"title": "Count the king's squares",
             "text": "Kings are mated by their own pieces as often as by yours. A king surrounded by its own pawns "
                     "only needs one more check.",
             "quiz": {"q": "The three questions for 'is this check mate?' are:",
                      "options": ["Move, block, capture", "Attack, defend, trade", "Check, capture, threat"],
                      "answer": 0, "explain": "If the king can't move, nothing can block and the checker can't be taken, it's mate."}},
            {"title": "Mate against you",
             "text": "Use the same scan on their checks before every move. Many games end with a mate-in-one the "
                     "loser simply didn't look for."},
        ],
        "examples": {"kind": "puzzle", "themes": ["mateIn1"], "count": 3},
    },
    "l2_defender": {
        "intro": "If a piece is defended only once, the defender is the target.",
        "cards": [
            {"title": "Find the defender with a job",
             "text": "Look at what each enemy piece **protects**. A piece guarding something important (a mate "
                     "square, a loose piece) is overworked the moment you attack what it guards."},
            {"title": "Three ways to remove it",
             "text": "**Capture** it (even giving material), **chase** it with a pawn or a cheaper piece, or "
                     "**lure** it away with a check. Then take what it was guarding.",
             "quiz": {"q": "Their knight is the only defender of their queen. What is the plan?",
                      "options": ["Attack the queen", "Capture or chase the knight, then take the queen", "Trade queens"],
                      "answer": 1, "explain": "Remove the guard first; the queen is then loose."}},
        ],
        "examples": {"kind": "puzzle", "themes": ["capturingDefender"], "count": 3},
    },
    "l2_promotion": {
        "intro": "A pawn that reaches the last rank becomes a queen. Passed pawns win games.",
        "cards": [
            {"title": "Passed pawns must be pushed",
             "text": "A **passed pawn** has no enemy pawns in front of it or on the files next to it. Push it when "
                     "it's safe — every step forward ties down another enemy piece."},
            {"title": "The rule of the square",
             "text": "Draw a square from the pawn to its promotion rank. If the enemy king can step into that "
                     "square, it catches the pawn; if not, the pawn runs through.",
             "quiz": {"q": "Your pawn is on a5, their king on d4, and it's their move. Can the king catch it?",
                      "options": ["Yes — with the move, the king steps into the square", "No — it's too far", "Only if the pawn were on a4"],
                      "answer": 0, "explain": "The pawn's square runs a5–a8–d8–d5. The king on d4 is one step outside, but it's their move: Kc5 or Kd5 enters the square and catches the pawn."}},
            {"title": "Tricks near the end",
             "text": "Clear the way with a sacrifice, promote **with check**, or deflect the blocker. Watch for the "
                     "same tricks against you when their pawn reaches your half."},
        ],
        "examples": {"kind": "puzzle", "themes": ["advancedPawn", "promotion"], "count": 3},
    },
    "f_backrank": {
        "intro": "A king behind its own three pawns is one rook check away from mate.",
        "cards": [
            {"title": "The back-rank mate",
             "text": "If the king's escape squares are blocked by its own pawns, a rook or queen check on the back "
                     "rank is mate — unless a piece guards that rank."},
            {"title": "Deflect the guard",
             "text": "When one piece guards the back rank, attack or lure it away first. Then deliver the mate. "
                     "That's the most common mate in two.",
             "quiz": {"q": "How do you protect yourself from back-rank mates?",
                      "options": ["Keep both rooks on the 7th rank", "Make 'luft': a pawn move like h3 that gives the king a square",
                                  "Never castle"],
                      "answer": 1, "explain": "One small pawn move gives the king air for the rest of the game."}},
            {"title": "Mate in two: force it",
             "text": "In mate-in-two problems, start with the most forcing move: a check or a sacrifice that leaves "
                     "the king one square, then the mate."},
        ],
        "examples": {"kind": "puzzle", "themes": ["backRankMate", "mateIn2"], "count": 3},
    },
    "l2_double": {
        "intro": "A double attack creates two threats with one move. The defender can only answer one.",
        "cards": [
            {"title": "Check plus a threat",
             "text": "The strongest double attacks include a **check**: the king must answer, so the other attacked "
                     "piece falls. Queens are best at this because they move in eight directions."},
            {"title": "Loose pieces drop off",
             "text": "Every undefended piece is a target for a double attack. That's why the safety check matters: "
                     "two loose pieces on the board is almost always a fork waiting to happen.",
             "quiz": {"q": "Your queen can give check and attack an undefended rook at the same time. What happens?",
                      "options": ["They save the rook", "They must answer the check, then you take the rook", "Nothing"],
                      "answer": 1, "explain": "Check first, threat second — the classic queen fork."}},
        ],
        "examples": {"kind": "puzzle", "themes": ["fork"], "count": 3, "rating_min": 1000},
    },
    "l2_pins": {
        "intro": "A pinned piece can't move without exposing something more valuable behind it.",
        "cards": [
            {"title": "Absolute and relative pins",
             "text": "An **absolute pin** is against the king: the pinned piece can't legally move. A **relative "
                     "pin** is against a queen or rook: it can move, but you lose the piece behind."},
            {"title": "Attack the pinned piece",
             "text": "A pinned piece is frozen — attack it again, ideally with a **pawn**. It can't run away.",
             "quiz": {"q": "Their knight on f6 is pinned to their queen by your bishop on g5. What's the best follow-up?",
                      "options": ["Trade the bishop for the knight at once", "Attack the knight again, e.g. with a pawn or knight",
                                  "Retreat the bishop"],
                      "answer": 1, "explain": "Pile up on the pinned piece — it can't move without losing the queen."}},
            {"title": "Breaking a pin",
             "text": "When you're pinned: move the piece behind out of the line, block with a cheaper piece, or "
                     "chase the pinning piece with a pawn (…h6 against Bg5)."},
        ],
        "examples": {"kind": "puzzle", "themes": ["pin"], "count": 3},
    },
    "mg_f7": {
        "intro": "f7 (f2 for White) is defended only by the king at the start. Most opening disasters happen there.",
        "cards": [
            {"title": "Why f7?",
             "text": "Before castling, **f7 is guarded only by the king**. A bishop on c4 plus a knight on g5 or a queen on "
                     "h5/f3 already attack it twice. That's the idea behind the Fried Liver, Légal's mate and Scholar's mate."},
            {"title": "The typical sacrifice",
             "text": "**Bxf7+ or Nxf7** drags the king out: after Kxf7, checks like **Ng5+** or **Qf3+** win back material "
                     "or start a hunt. Look for it whenever the enemy king is still on e8 and f7 has one defender.",
             "quiz": {"q": "When is a sacrifice on f7 most promising?",
                      "options": ["When the king has castled", "When the king is still on e8 and your pieces are developed",
                                  "When f7 is defended by a rook and the queen"],
                      "answer": 1, "explain": "An uncastled king plus a lead in development is the classic setting."}},
            {"title": "Defending your own f7",
             "text": "Castle early, keep a knight on f6 (it guards h7 and blocks Qh5 ideas), and don't move the f-pawn "
                     "early. If you play the Caro-Kann or King's Indian, f7 is safer — but still check every Bc4/Ng5 setup."},
        ],
        "examples": {"kind": "puzzle", "themes": ["attackingF2F7"], "count": 3},
    },
    "mg_greek_gift": {
        "intro": "The Greek gift — Bxh7+, then Ng5+ and Qh5 — is the most famous attacking pattern in chess.",
        "cards": [
            {"title": "The pattern",
             "text": "**Bxh7+! Kxh7 Ng5+** — the knight checks, and **Qh5** (or Qd3/Qg4) arrives with a mating attack on "
                     "h7. It works when: your **bishop is on d3**, a **knight can reach g5**, your **queen can reach h5**, and "
                     "Black has **no knight on f6** to defend h7."},
            {"title": "Check before you sacrifice",
             "text": "After **Ng5+**, Black's king has three options: **...Kg8** (Qh5 threatens mate), **...Kg6** (the queen "
                     "and pawns chase it), **...Kh6** (discovered checks). Make sure each one loses before you give the "
                     "bishop.",
             "quiz": {"q": "Which defender most often stops the Greek gift?",
                      "options": ["A knight on f6", "A rook on e8", "A pawn on a6"],
                      "answer": 0, "explain": "A knight on f6 guards h7 and h5 — remove it or wait until it's gone."}},
            {"title": "In your openings",
             "text": "The **French Advance (Bd3)**, the **London (Bd3 + Ne5)** and the **Italian (Bd3 after d4)** all lead to "
                     "Greek-gift chances. As Black in the King's Indian, the same idea runs on the other wing."},
        ],
        "examples": {"kind": "puzzle", "themes": ["kingsideAttack"], "count": 3},
    },
    "mg_exposed": {
        "intro": "When the enemy king has lost its pawn shield, the attack must be finished — fast and with checks.",
        "cards": [
            {"title": "Checks, then quiet killers",
             "text": "Against an exposed king, start with **checks** to drive it into the open, but look for the **quiet "
                     "move** that brings one more attacker — often stronger than another check."},
            {"title": "Every piece joins",
             "text": "Bring the pieces that aren't attacking yet — a rook lift (**Re3-g3**), a knight to f5/h5, a pawn push "
                     "that opens a file. The defender's pieces are far away; yours must arrive first.",
             "quiz": {"q": "The enemy king is exposed but you have no check that wins. What next?",
                      "options": ["Trade queens", "Bring another attacker with a quiet move", "Retreat to defend"],
                      "answer": 1, "explain": "A quiet move that adds an attacker often decides the game."}},
        ],
        "examples": {"kind": "puzzle", "themes": ["exposedKing"], "count": 3, "max_moves": 9},
    },
}

from .teaching_content_more import LEARN_MORE  # noqa: E402  (Phase 7g: Levels 2–8)

LEARN.update(LEARN_MORE)

PIECE_NAME = {chess.PAWN: "pawn", chess.KNIGHT: "knight", chess.BISHOP: "bishop", chess.ROOK: "rook",
              chess.QUEEN: "queen", chess.KING: "king"}
VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}


def _material(b: chess.Board, color: bool) -> int:
    return sum(VALUE[p.piece_type] * (1 if p.color == color else -1) for p in b.piece_map().values())


def narrate(board: chess.Board, mv: chess.Move, me: bool) -> str:
    """One sentence describing a move from the facts of the position (no engine, no guessing)."""
    p = board.piece_at(mv.from_square)
    who = "You" if board.turn == me else "They"
    san = board.san(mv)
    parts = [f"{who} play {san}"]
    cap = board.piece_at(mv.to_square)
    if board.is_en_passant(mv):
        parts.append("taking a pawn en passant")
    elif cap:
        parts.append(f"capturing the {PIECE_NAME[cap.piece_type]}")
    if mv.promotion:
        parts.append(f"promoting to a {PIECE_NAME[mv.promotion]}")
    after = board.copy()
    after.push(mv)
    if after.is_checkmate():
        return f"{', '.join(parts)} — checkmate."
    hits = []
    for sq in after.attacks(mv.to_square):
        t = after.piece_at(sq)
        if t and t.color != p.color and t.piece_type not in (chess.PAWN,):
            hits.append("the king" if t.piece_type == chess.KING else f"the {PIECE_NAME[t.piece_type]} on {chess.square_name(sq)}")
    if after.is_check():
        parts.append("with check")
        hits = [h for h in hits if h != "the king"]
    if hits:
        parts.append(("and it also attacks " if after.is_check() else "attacking ") + " and ".join(hits[:2]))
    return ", ".join(parts) + "."


def examples(unit_id: str) -> list[dict]:
    """Worked examples for a unit's Learn step, from the puzzle database."""
    from .teaching import loose_pieces, spot_positions

    spec = LEARN.get(unit_id, {}).get("examples")
    if not spec:
        return []
    out: list[dict] = []
    if spec["kind"] == "spot":
        for pos in spot_positions(spec["count"] + 2, rating_max=1100):
            if not pos["answer"]:
                continue
            b = chess.Board(pos["fen"])
            lines = []
            for name in pos["answer"]:
                sq = chess.parse_square(name)
                pc = b.piece_at(sq)
                att = [a for a in b.attackers(not pc.color, sq)]
                cheapest = min(att, key=lambda a: VALUE[b.piece_at(a).piece_type] or 100)
                ap = b.piece_at(cheapest)
                owner = "Your" if pc.color == b.turn else "Their"
                defended = bool(b.attackers(pc.color, sq))
                why = (f"attacked by the {PIECE_NAME[ap.piece_type]} on {chess.square_name(cheapest)}, which is cheaper"
                       if defended else f"attacked by the {PIECE_NAME[ap.piece_type]} on {chess.square_name(cheapest)} and not defended")
                lines.append(f"{owner} {PIECE_NAME[pc.piece_type]} on {name} is loose: {why}.")
            out.append({"fen": pos["fen"], "orientation": pos["orientation"], "highlight": pos["answer"], "moves": [],
                        "steps": [{"fen": pos["fen"], "text": " ".join(lines)}]})
            if len(out) >= spec["count"]:
                break
        return out

    lo, hi = spec.get("rating_min", 600), spec.get("rating_max", 1300)
    with db.session() as c:
        for theme in spec["themes"] * 2:
            if len(out) >= spec["count"]:
                break
            ids = [r[0] for r in c.execute(
                "SELECT puzzle_id FROM puzzle_themes WHERE theme = ? AND rating BETWEEN ? AND ? LIMIT 200", (theme, lo, hi))]
            random.shuffle(ids)
            for pid in ids[:40]:
                row = c.execute("SELECT fen, moves, popularity FROM puzzles WHERE id = ?", (pid,)).fetchone()
                if not row or (row["popularity"] or 0) < 85:
                    continue
                moves = row["moves"].split()
                if len(moves) > spec.get("max_moves", 5):
                    continue
                b = chess.Board(row["fen"])
                b.push(chess.Move.from_uci(moves[0]))
                me = b.turn
                start_mat = _material(b, me)
                steps = [{"fen": b.fen(), "text": "Your move. Before reading on, find the idea yourself."}]
                for u in moves[1:]:
                    mv = chess.Move.from_uci(u)
                    text = narrate(b, mv, me)
                    b.push(mv)
                    steps.append({"fen": b.fen(), "text": text, "move": u})
                gain = _material(b, me) - start_mat
                if not b.is_checkmate() and gain > 0:
                    steps[-1]["text"] += f" You're {gain} point{'s' if gain != 1 else ''} of material up."
                out.append({"fen": steps[0]["fen"], "orientation": "white" if me == chess.WHITE else "black",
                            "highlight": [], "moves": moves[1:], "steps": steps})
                break
    return out


def learn(unit_id: str) -> dict:
    spec = LEARN.get(unit_id)
    if not spec:
        raise KeyError(unit_id)
    return {"unit_id": unit_id, "intro": spec["intro"], "cards": spec["cards"], "examples": examples(unit_id)}
