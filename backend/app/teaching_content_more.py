"""Phase 7g — Learn content for the Level 2–8 tactics, calculation and endgame units.

Same format as teaching_content.LEARN (cards with check questions + worked examples from the puzzle DB,
narrated move by move from the position). Merged into LEARN at import; checked by scripts.validate_teaching.
"""

from __future__ import annotations


def _ex(*themes: str, lo: int = 900, hi: int = 1800, max_moves: int = 5) -> dict:
    return {"kind": "puzzle", "themes": list(themes), "count": 3, "rating_min": lo, "rating_max": hi, "max_moves": max_moves}


LEARN_MORE: dict[str, dict] = {
    # ------------------------------------------------------------------ Level 2–3
    "l2_pawn_endings": {
        "intro": "Pawn endgames are pure calculation: no pieces to hide behind, every tempo counts.",
        "cards": [
            {"title": "The king is a fighting piece",
             "text": "In a pawn endgame, **activate your king first** — the side whose king reaches the centre or the "
                     "enemy pawns first usually wins."},
            {"title": "Count the race",
             "text": "When both sides have passed pawns, **count moves to promotion** for each. One tempo decides the game. "
                     "Remember checks: queening with check can win a race you'd otherwise lose.",
             "quiz": {"q": "Your pawn needs 4 moves to queen, theirs needs 4 and it's your move. Who wins the race?",
                      "options": ["You queen first", "They queen first", "Both queen — it depends what happens next"],
                      "answer": 2, "explain": "You queen first, they queen next move — then it depends on checks and captures."}},
            {"title": "The outside passed pawn",
             "text": "A passed pawn **far from the other pawns** is a decoy: the enemy king must chase it, and your king "
                     "eats the pawns it left behind."},
        ],
        "examples": _ex("pawnEndgame", lo=800, hi=1600),
    },
    "c_pins": {
        "intro": "Pins and skewers are line tactics: a bishop, rook or queen attacks two pieces standing on one line.",
        "cards": [
            {"title": "Pin vs skewer",
             "text": "A **pin** attacks a piece that can't move without exposing a **more valuable** piece behind it. A "
                     "**skewer** is the reverse: the **valuable** piece is in front — it must move, and you take the one behind."},
            {"title": "Exploit the pin",
             "text": "A pinned piece **doesn't really defend**: count it out. Attack it again (a pawn is ideal) — it can't "
                     "run away.",
             "quiz": {"q": "A knight is pinned to its king and defends a rook. Is the rook defended?",
                      "options": ["Yes", "No — the pinned knight can't legally recapture", "Only if it's their move"],
                      "answer": 1, "explain": "An absolutely pinned piece can't move, so it can't recapture."}},
            {"title": "Skewers with check",
             "text": "Checking skewers are the deadliest: the king must move and the queen or rook behind it falls. Look "
                     "for them whenever the king and a heavy piece share a line."},
        ],
        "examples": _ex("pin", "skewer"),
    },
    "c_discovered": {
        "intro": "A discovered attack: one piece moves out of the way, the piece behind it attacks.",
        "cards": [
            {"title": "Two threats in one move",
             "text": "The moving piece can make **its own threat** while unveiling the line piece behind it. The opponent "
                     "can rarely meet both."},
            {"title": "Discovered check and double check",
             "text": "If the unveiled piece gives **check**, the moving piece can go anywhere — even capture the queen. In a "
                     "**double check** both pieces give check: the **only** answer is a king move.",
             "quiz": {"q": "What's the only legal answer to a double check?",
                      "options": ["Block one check", "Capture one checking piece", "Move the king"],
                      "answer": 2, "explain": "You can't block or capture two checkers at once — the king must move."}},
            {"title": "Spot the battery",
             "text": "Look for your **bishop/rook/queen behind your own piece** pointing at the enemy king or queen. That "
                     "battery is a discovered attack waiting to happen — for both sides."},
        ],
        "examples": _ex("discoveredAttack", "doubleCheck"),
    },
    "l3_trapped": {
        "intro": "A piece with no safe square is as good as lost. Hunt them — and keep yours free.",
        "cards": [
            {"title": "Where pieces get trapped",
             "text": "**Bishops** on a7/h7/a2/h2 (one pawn push cages them), **knights** on the rim, a **queen** grabbing "
                     "b2/b7 or a pawn in enemy territory. Before grabbing, count the piece's escape squares."},
            {"title": "Take away squares, then attack",
             "text": "First cover the escape squares with pawns, **then** attack the piece. Often a quiet pawn move does it.",
             "quiz": {"q": "Your opponent's bishop takes a pawn on a7 and your pawn can go to b6. What happens?",
                      "options": ["Nothing", "The bishop is trapped — b6 cuts it off", "You lose the pawn on b6"],
                      "answer": 1, "explain": "With b6, the bishop on a7 has no way out — that's the Noah's Ark idea."}},
        ],
        "examples": _ex("trappedPiece"),
    },
    "l3_long": {
        "intro": "A three-move combination is calculation you must finish before you start it.",
        "cards": [
            {"title": "Forcing moves first",
             "text": "Combinations are built from **checks, captures and threats**. The more forcing your moves, the "
                     "fewer replies you need to calculate."},
            {"title": "Calculate to a quiet position",
             "text": "Don't stop calculating when you win material — stop when **the position is quiet** and you can "
                     "count. Check the opponent's **best** defence at every step, not the one you hope for.",
             "quiz": {"q": "When can you stop calculating a combination?",
                      "options": ["As soon as you win material", "When the position is quiet and you can evaluate it",
                                  "After exactly three moves"],
                      "answer": 1, "explain": "A capture-back or check at the end can change everything."}},
            {"title": "Candidate moves",
             "text": "List **all** checks and captures first, even silly-looking ones. The winning move is often the one "
                     "you'd never consider without the list."},
        ],
        "examples": _ex("long", lo=1000, hi=1700, max_moves=7),
    },
    "l3_rook_endings": {
        "intro": "Half of all endgames are rook endgames. Activity beats material.",
        "cards": [
            {"title": "Rooks behind passed pawns",
             "text": "Put your rook **behind** a passed pawn — yours (it pushes) or theirs (it stops it). In front, the "
                     "rook just blocks."},
            {"title": "Active rook, active king",
             "text": "An **active rook** (attacking pawns, cutting off the king) is worth about a pawn. A passive rook "
                     "tied to defence often loses even with equal material. Cut the enemy king off along a rank or file.",
             "quiz": {"q": "Where does a rook belong relative to a passed pawn?",
                      "options": ["In front of it", "Behind it", "On the side"],
                      "answer": 1, "explain": "Behind the pawn, the rook's range grows as the pawn advances."}},
            {"title": "Know the two positions",
             "text": "Lucena (how to win with an extra pawn) and Philidor (how to draw a pawn down) are in the endgame "
                     "course — most rook endings reduce to one of them."},
        ],
        "examples": _ex("rookEndgame"),
    },
    # ------------------------------------------------------------------ Level 4
    "c_deflection": {
        "intro": "Deflection drags a defender away; attraction lures a piece onto a fatal square.",
        "cards": [
            {"title": "Deflection",
             "text": "Find the defender with a job (guarding the back rank, a piece, a mate square). Attack it or offer it "
                     "something it must take — when it leaves, its job is undone."},
            {"title": "Attraction (decoy)",
             "text": "**Attraction** sacrifices to bring the king or queen onto a square where a fork, mate or skewer "
                     "follows. Typical: a sacrifice on f7/f2 or h7 to drag the king out.",
             "quiz": {"q": "Your sacrifice forces the king to f7, and then a knight forks king and queen. What was the sacrifice?",
                      "options": ["Deflection", "Attraction", "Interference"],
                      "answer": 1, "explain": "You lured (attracted) the king to the fork square."}},
            {"title": "Overloading",
             "text": "A piece defending **two** things is **overloaded**: attack one, and the other falls. Look for "
                     "defenders with two jobs."},
        ],
        "examples": _ex("deflection", "attraction"),
    },
    "l4_patterns": {
        "intro": "Four mating patterns that decide thousands of games: smothered, Arabian, Anastasia's and Boden's.",
        "cards": [
            {"title": "Smothered mate",
             "text": "A **knight** mates a king boxed in by its own pieces — classically Nf7# against a king on h8 "
                     "surrounded by Rg8 and pawns. The famous setup: **Qg8+!! Rxg8 Nf7#**."},
            {"title": "Arabian and Anastasia's mate",
             "text": "**Arabian**: rook and knight against a cornered king — the knight guards the rook and the escape "
                     "square. **Anastasia's**: a knight on e7 takes away g8/g6, and a rook or queen mates on the h-file.",
             "quiz": {"q": "Which piece delivers a smothered mate?",
                      "options": ["The queen", "A knight", "A rook"],
                      "answer": 1, "explain": "Only a knight can check a king that's completely surrounded."}},
            {"title": "Boden's mate",
             "text": "Two **bishops on crossing diagonals** mate a king castled queenside (c8) when its own pieces block "
                     "d7 and b8. It usually starts with a queen sacrifice on c6/c3."},
        ],
        "examples": _ex("smotheredMate", "arabianMate", "anastasiaMate", "bodenMate", lo=800, hi=1900),
    },
    "c_mates": {
        "intro": "Mating attacks: force the play with checks until the king has no squares left.",
        "cards": [
            {"title": "Count the king's squares",
             "text": "Before each check, count the king's **flight squares**. The best check usually takes away the most "
                     "squares — or drives the king toward your other pieces."},
            {"title": "Sacrifice the defender",
             "text": "Many mates in two or three start by **capturing a defender** (often with a sacrifice) so the final "
                     "check has no answer.",
             "quiz": {"q": "You have two checks: one leaves the king 3 squares, one leaves it 1. Which do you look at first?",
                      "options": ["The one leaving 3 squares", "The one leaving 1 square", "Neither — look for captures"],
                      "answer": 1, "explain": "Fewer flight squares means fewer defences — mates come from there."}},
        ],
        "examples": _ex("mateIn2", "mateIn3", lo=1100, hi=1900),
    },
    # ------------------------------------------------------------------ Level 5
    "a_lines": {
        "intro": "Clearance, interference and x-rays: the geometry of lines and squares.",
        "cards": [
            {"title": "Clearance",
             "text": "A piece is **in the way** of your own attack — move it with tempo (a check or capture) to clear the "
                     "square or line for another piece."},
            {"title": "Interference",
             "text": "Put a piece **between** an enemy defender and what it defends. Even if it can be captured, the "
                     "capture breaks the defence.",
             "quiz": {"q": "Their rook on d8 defends their queen on d2. You put a knight on d5. What's that called?",
                      "options": ["Clearance", "Interference", "X-ray"],
                      "answer": 1, "explain": "The knight interferes with the rook's line to the queen."}},
            {"title": "X-ray",
             "text": "A line piece acts **through** another: your rook supports a square even behind an enemy rook, or "
                     "attacks a piece behind the one in front."},
        ],
        "examples": _ex("clearance", "interference", "xRayAttack", lo=1200, hi=2000),
    },
    "l5_patterns": {
        "intro": "Three more mating nets: the hook, the dovetail and the double-bishop mate.",
        "cards": [
            {"title": "Hook mate",
             "text": "Rook, knight and pawn: the **rook** checks next to the king, the **knight** protects the rook and "
                     "the **pawn** protects the knight. The king can't take or escape."},
            {"title": "Dovetail mate",
             "text": "The **queen** checks diagonally next to the king, and the king's own pieces block the two squares "
                     "behind it — the shape looks like a dovetail.",
             "quiz": {"q": "In a dovetail mate, what blocks the king's escape squares?",
                      "options": ["Your pawns", "The king's own pieces", "Your rooks"],
                      "answer": 1, "explain": "The king's own pieces stand on the two diagonal squares behind it."}},
            {"title": "Double-bishop mate",
             "text": "Two bishops on **adjacent diagonals** cover every square around a king trapped in the corner or on "
                     "the edge. Open the diagonals with sacrifices first."},
        ],
        "examples": _ex("hookMate", "dovetailMate", "doubleBishopMate", lo=1100, hi=2000),
    },
    "a_quiet": {
        "intro": "Quiet moves, in-between moves and only-moves: what strong players find when checks run out.",
        "cards": [
            {"title": "The quiet killer",
             "text": "A **quiet move** neither checks nor captures — but creates a threat that can't be parried. Look for "
                     "it when your checks only chase the king around."},
            {"title": "Zwischenzug",
             "text": "Before the expected recapture, play an **in-between move** (often a check or a bigger threat) that "
                     "improves your position first. Always ask: *do I have to recapture right now?*",
             "quiz": {"q": "They take your knight. Before recapturing you give a check that wins their rook. What was that?",
                      "options": ["A zwischenzug", "A deflection", "A pin"],
                      "answer": 0, "explain": "An in-between move played instead of the automatic recapture."}},
            {"title": "Only-moves in defence",
             "text": "When attacked, list **every** legal defence before despairing. Many lost-looking positions have one "
                     "move that holds — a counter-check, a block, a desperado."},
        ],
        "examples": _ex("quietMove", "intermezzo", "defensiveMove", lo=1200, hi=2000),
    },
    "a_zugzwang": {
        "intro": "Zugzwang: every move makes the position worse — the obligation to move is the problem.",
        "cards": [
            {"title": "What zugzwang means",
             "text": "In **zugzwang**, the side to move would love to pass. It's most common in **king and pawn "
                     "endgames**, where a tempo move (a spare pawn move or a king step) decides."},
            {"title": "Triangulation and spare tempi",
             "text": "**Triangulation**: the king walks a triangle of three squares to lose a tempo and hand the move "
                     "back. **Spare pawn moves** do the same. Keep them in reserve.",
             "quiz": {"q": "Why would a king walk in a small triangle?",
                      "options": ["To guard more squares", "To lose a tempo and give the opponent the move", "To avoid checks"],
                      "answer": 1, "explain": "Triangulation passes the move to the opponent, putting them in zugzwang."}},
        ],
        "examples": _ex("zugzwang", lo=1100, hi=2000),
    },
    # ------------------------------------------------------------------ Level 6
    "a_sacrifice": {
        "intro": "Sacrifices that break the king's shelter — the heart of attacking chess.",
        "cards": [
            {"title": "Why sacrifice?",
             "text": "Material only matters if the pieces can play. A sacrifice that **removes the pawn shield** or "
                     "**opens a file** toward the king trades material for time and attackers."},
            {"title": "The attacker's count",
             "text": "Before sacrificing, count **attackers vs defenders** around the king after the sacrifice. If you "
                     "have more — and forcing moves to bring them — go.",
             "quiz": {"q": "After your sacrifice you have 3 attackers near their king and they have 1 defender. What next?",
                      "options": ["Trade queens", "Keep forcing with checks and threats", "Win back material slowly"],
                      "answer": 1, "explain": "Don't give them time — forcing moves keep the defence from regrouping."}},
        ],
        "examples": _ex("sacrifice", "exposedKing", lo=1300, hi=2100),
    },
    "l6_wings": {
        "intro": "Attacks on the queenside — against a king castled long, or with a pawn majority.",
        "cards": [
            {"title": "Against a king on c1/c8",
             "text": "Open the **b- and c-files**, aim bishops at **a2/a7 and b2/b7**, and push the a/b-pawns. The same "
                     "ideas as a kingside attack, mirrored."},
            {"title": "Switching wings",
             "text": "Strong attackers **switch**: tie the defender to one wing, then break through on the other before "
                     "the pieces can cross over.",
             "quiz": {"q": "Their king is castled queenside. Which files do you want open?",
                      "options": ["f and g", "b and c", "d and e"],
                      "answer": 1, "explain": "The b- and c-files lead straight to a king on c8 or b8."}},
        ],
        "examples": _ex("queensideAttack", lo=1200, hi=2100),
    },
    "l6_long": {
        "intro": "Long combinations: four moves and more, calculated before you touch a piece.",
        "cards": [
            {"title": "Visualise, then verify",
             "text": "Hold the position in your head after each move. Check: **what changed?** Which pieces moved, which "
                     "lines opened, which squares are now undefended."},
            {"title": "Stop and evaluate",
             "text": "At the end of a long line, **stop and evaluate** honestly: count material, king safety, threats. "
                     "If you're unsure, the line isn't finished.",
             "quiz": {"q": "Halfway through a long line you're no longer sure where a piece is. What do you do?",
                      "options": ["Play the first move and see", "Go back and recalculate the line from the start",
                                  "Assume it still works"],
                      "answer": 1, "explain": "Recalculate calmly — a fuzzy picture causes most combination blunders."}},
        ],
        "examples": _ex("veryLong", "mateIn4", lo=1400, hi=2200, max_moves=11),
    },
    "l6_minor_endings": {
        "intro": "Bishop and knight endgames: good bishops, bad bishops, and when the knight is better.",
        "cards": [
            {"title": "Good vs bad bishop",
             "text": "A bishop is **bad** when your pawns stand on its colour and block it. Put your pawns on the "
                     "**opposite colour** of your bishop."},
            {"title": "Knight or bishop?",
             "text": "**Bishops** love open positions with pawns on **both wings**. **Knights** love closed positions and "
                     "**outposts**. Opposite-coloured bishops are often a draw — even a pawn or two down.",
             "quiz": {"q": "Pawns on both wings, open position. Which minor piece do you want?",
                      "options": ["Knight", "Bishop", "It doesn't matter"],
                      "answer": 1, "explain": "The bishop's long range covers both wings at once."}},
        ],
        "examples": _ex("bishopEndgame", "knightEndgame", lo=1200, hi=2000),
    },
    "l6_queen_endings": {
        "intro": "Queen endgames: centralise, shelter your king, and push the passed pawn.",
        "cards": [
            {"title": "Centralise the queen",
             "text": "A **central queen** attacks everywhere and stops checks. The side whose king is safer from checks "
                     "usually wins."},
            {"title": "Perpetual check",
             "text": "The defender's best weapon is **perpetual check**. Before pushing your passed pawn, make sure your "
                     "king can hide from checks (often in front of or next to its own pawn).",
             "quiz": {"q": "You're a pawn up in a queen endgame. What's the opponent's main drawing chance?",
                      "options": ["Stalemate", "Perpetual check", "Trading queens"],
                      "answer": 1, "explain": "Endless checks — so build a shelter for your king first."}},
        ],
        "examples": _ex("queenEndgame", "queenRookEndgame", lo=1200, hi=2000),
    },
    # ------------------------------------------------------------------ Level 7–8 (master level)
    "l7_tactics": {
        "intro": "Master-level tactics: sacrifices, quiet moves and in-between moves combined.",
        "cards": [
            {"title": "Combinations of combinations",
             "text": "At this level the motifs **stack**: a deflection that sets up a quiet move, a zwischenzug inside a "
                     "sacrifice. Name every motif you see in a position before calculating."},
            {"title": "Prophylaxis inside tactics",
             "text": "Strong combinations often include **one quiet defensive move** that removes the opponent's only "
                     "counter-chance, then the attack finishes.",
             "quiz": {"q": "Your attack is strong but they have one counter-check. What's the master's approach?",
                      "options": ["Ignore it", "Spend one move removing it, then attack", "Trade queens"],
                      "answer": 1, "explain": "Kill the counterplay first — the attack will still be there."}},
        ],
        "examples": _ex("sacrifice", "quietMove", "intermezzo", lo=1800, hi=2400),
    },
    "l7_calc": {
        "intro": "Deep calculation: long forcing lines at master strength.",
        "cards": [
            {"title": "Branches, not lines",
             "text": "At this level the opponent has **several** good defences. Calculate a tree: your move, their 2–3 best "
                     "replies, your answer to each."},
            {"title": "Blunder-check the final position",
             "text": "Most deep-calculation errors happen at the **end** of the line — a missed check or capture. Look at "
                     "the final position as if it were a new puzzle.",
             "quiz": {"q": "Where do most long-calculation errors happen?",
                      "options": ["At the first move", "In the final position", "In the middle"],
                      "answer": 1, "explain": "The last position is the one you've looked at least carefully."}},
        ],
        "examples": _ex("veryLong", "mateIn4", lo=1900, hi=2500, max_moves=11),
    },
    "l7_endings": {
        "intro": "Master endgames: rook and pawn technique at the highest level.",
        "cards": [
            {"title": "Technique is a plan",
             "text": "Winning a won endgame is about **plans**: improve the worst piece, create a second weakness, then "
                     "break through. Don't hurry — but don't drift."},
            {"title": "The principle of two weaknesses",
             "text": "One weakness can be defended. **Two** — usually on opposite wings — overload the defence.",
             "quiz": {"q": "The defender holds your passed pawn. What's the plan?",
                      "options": ["Push anyway", "Create a second weakness on the other wing", "Offer a draw"],
                      "answer": 1, "explain": "Two weaknesses stretch the defence until it breaks."}},
        ],
        "examples": _ex("rookEndgame", "pawnEndgame", lo=1800, hi=2400),
    },
    "l8_tactics": {
        "intro": "Grandmaster geometry: clearance, interference, deflection and defence at the top level.",
        "cards": [
            {"title": "See the whole board",
             "text": "Top-level tactics often involve **pieces far from the action** — a rook on the first rank, a bishop "
                     "across the board. Check every line piece's reach before calculating."},
            {"title": "Defence is tactics too",
             "text": "Half of top-level tactics are **defensive**: an only-move, a counter-sacrifice, a fortress. Always "
                     "solve the position for **both** sides.",
             "quiz": {"q": "You're under attack. What's the first thing to look for?",
                      "options": ["A resign button", "Forcing counter-moves (checks, captures, threats)", "Passive defence"],
                      "answer": 1, "explain": "Counter-threats often beat passive defence."}},
        ],
        "examples": _ex("clearance", "interference", "deflection", "defensiveMove", lo=2000, hi=2600),
    },
    "l8_calc": {
        "intro": "Calculation at the top: very long, precise lines.",
        "cards": [
            {"title": "Economy",
             "text": "Grandmasters calculate **less but better**: they prune bad branches early using intuition and "
                     "patterns, then calculate the critical line very deeply."},
            {"title": "Trust, then check",
             "text": "Use intuition to pick the candidate, calculation to **verify** it. If calculation refutes your "
                     "intuition, believe the calculation.",
             "quiz": {"q": "Intuition says sacrifice, calculation finds a refutation. What do you do?",
                      "options": ["Sacrifice anyway", "Believe the calculation", "Toss a coin"],
                      "answer": 1, "explain": "A concrete refutation beats any feeling."}},
        ],
        "examples": _ex("veryLong", lo=2000, hi=2700, max_moves=11),
    },
    "l8_endings": {
        "intro": "Grandmaster endgames: queen, bishop and knight endings at the top level.",
        "cards": [
            {"title": "Fortresses",
             "text": "At the top, the defender's dream is a **fortress** — a position the attacker can't break even with "
                     "extra material. Recognise them early, for both sides."},
            {"title": "Zugzwang as a weapon",
             "text": "In minor-piece and queen endings, the winning idea is often **zugzwang**: improve until every "
                     "defender's move worsens the position.",
             "quiz": {"q": "You're two pawns up but can't break through. What should you check?",
                      "options": ["Whether it's a fortress", "Whether to resign", "Nothing — keep shuffling"],
                      "answer": 0, "explain": "If it's a fortress, find a different plan (a sacrifice to break it, or zugzwang)."}},
        ],
        "examples": _ex("queenEndgame", "bishopEndgame", "knightEndgame", lo=1900, hi=2600),
    },
}
