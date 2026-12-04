"""Lesson library: opening principles, traps, middlegame judgment and saving lost games.

Step types the lesson player understands:
  text      {text, fen?, moves?, orientation?, arrows?}          a slide (moves = SAN from the start)
  walk      {moves, comments: {ply: text}, orientation}         step through a line with commentary
  play      {moves, side, intro}                                you play one side of the line from memory
  judgment  {kind: "queen" | "minor" | "rook", count}            trade-or-keep quizzes from YOUR games
  puzzles   {theme, count}                                      a short puzzle set on the theme

Every trap is checked by scripts/validate_lessons.py (legal moves, claimed mate / material).
"""

from __future__ import annotations

LESSONS: list[dict] = [
    # ------------------------------------------------------------ openings
    {
        "id": "op_principles", "group": "openings", "title": "Opening principles",
        "summary": "Center, development, king safety — and the three classic beginner mistakes.",
        "steps": [
            {"type": "text", "text": "The opening has three jobs: **control the center**, **develop your pieces**, "
                                     "and **castle**. Every move should do at least one of them.", "moves": "e4 e5 Nf3 Nc6"},
            {"type": "text", "text": "Develop knights before bishops — they have fewer good squares, so their best squares "
                                     "(f3/c3, f6/c6) are clear early.", "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6",
             "arrows": ["g1f3", "b1c3"]},
            {"type": "text", "text": "Don't move the same piece twice and don't bring the queen out early: it gets "
                                     "chased while your opponent develops with tempo.", "moves": "e4 e5 Qh5 Nc6 Bc4 g6 Qf3 Nf6",
             "arrows": ["h5f3"]},
            {"type": "walk", "orientation": "white", "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 cxd4 Bb4+ Bd2 Bxd2+ Nbxd2 d5",
             "comments": {"1": "Grab the center.", "3": "Develop with a threat on e5.", "5": "Bishop aims at f7, the weakest square.",
                          "7": "Prepare d4 to build a big center.", "9": "Strike in the center.",
                          "13": "Block the check while developing.", "16": "Black hits back in the center — the right reaction."}},
            {"type": "puzzles", "theme": "opening", "count": 5},
        ],
    },
    # --------------------------------------------------------------- traps
    {
        "id": "trap_legal", "group": "traps", "title": "Légal's Mate", "opening": "e5", "side": "white",
        "summary": "Sacrifice the queen, mate with three minor pieces — punishes an early pin.",
        "steps": [
            {"type": "walk", "orientation": "white", "moves": "e4 e5 Nf3 d6 Bc4 Bg4 Nc3 g6 Nxe5 Bxd1 Bxf7+ Ke7 Nd5#",
             "comments": {"6": "Black pins the knight to the queen…", "8": "…but this slow move is a mistake.",
                          "9": "The pin is fake! Nxe5 offers the queen.", "10": "Greed: Black takes the queen.",
                          "11": "Check!", "13": "Checkmate with three minor pieces."}},
            {"type": "text", "text": "**For Black:** if White plays Nxe5, don't grab the queen — play ...dxe5 and stay a piece up after "
                                     "Qxg4. **The lesson:** a pin on a knight is only real if the piece behind it can't be given up."},
            {"type": "play", "side": "white", "moves": "e4 e5 Nf3 d6 Bc4 Bg4 Nc3 g6 Nxe5 Bxd1 Bxf7+ Ke7 Nd5#",
             "intro": "Your turn: play White's moves and deliver Légal's mate."},
        ],
    },
    {
        "id": "trap_blackburne", "group": "traps", "title": "Blackburne Shilling Gambit", "opening": "italian", "side": "black",
        "summary": "A cheeky Black trap against the Italian — know it so it never happens to you.",
        "steps": [
            {"type": "walk", "orientation": "black", "moves": "e4 e5 Nf3 Nc6 Bc4 Nd4 Nxe5 Qg5 Nxf7 Qxg2 Rf1 Qxe4+ Be2 Nf3#",
             "comments": {"6": "A dubious move that sets a trap.", "7": "Natural but wrong: White grabs a pawn.",
                          "8": "Double attack on e5 and g2.", "9": "Greedy — forks queen and rook, but…",
                          "10": "…Black's attack comes first.", "12": "Check, winning the e-pawn.", "14": "Smothered-style mate."}},
            {"type": "text", "text": "**As White:** after 3...Nd4 just castle or play Nxd4 — never take on e5. "
                                     "**The lesson:** count your opponent's threats before grabbing material."},
            {"type": "play", "side": "black", "moves": "e4 e5 Nf3 Nc6 Bc4 Nd4 Nxe5 Qg5 Nxf7 Qxg2 Rf1 Qxe4+ Be2 Nf3#",
             "intro": "Play Black and spring the trap."},
        ],
    },
    {
        "id": "trap_englund", "group": "traps", "title": "Englund Gambit trap", "opening": "london", "side": "black",
        "summary": "Against 1.d4: a queen raid that ends in mate on c1 if White isn't careful.",
        "steps": [
            {"type": "walk", "orientation": "black", "moves": "d4 e5 dxe5 Nc6 Nf3 Qe7 Bf4 Qb4+ Bd2 Qxb2 Bc3 Bb4 Qd2 Bxc3 Qxc3 Qc1#",
             "comments": {"6": "Hitting e5 and preparing ...Qb4+.", "8": "Check and attack on b2.", "10": "The queen raid.",
                          "11": "Trying to trap the queen…", "12": "…but this pin wins.", "16": "Mate on the back rank."}},
            {"type": "text", "text": "**As White:** after 3...Qe7 play Qd5 or Nc3 and keep it simple. "
                                     "**The lesson:** a queen raid on b2 is dangerous for the raider — but check the back rank first!"},
            {"type": "play", "side": "black", "moves": "d4 e5 dxe5 Nc6 Nf3 Qe7 Bf4 Qb4+ Bd2 Qxb2 Bc3 Bb4 Qd2 Bxc3 Qxc3 Qc1#",
             "intro": "Play Black and mate on c1."},
        ],
    },
    {
        "id": "trap_elephant", "group": "traps", "title": "Elephant Trap", "opening": "qgd", "side": "black",
        "summary": "In the Queen's Gambit Declined, White's 'free' pawn on d5 loses a piece.",
        "steps": [
            {"type": "walk", "orientation": "black", "moves": "d4 d5 c4 e6 Nc3 Nf6 Bg5 Nbd7 cxd5 exd5 Nxd5 Nxd5 Bxd8 Bb4+ Qd2 Bxd2+ Kxd2 Kxd8",
             "comments": {"8": "Looks like it hangs d5 because the knight on f6 is pinned…", "11": "White takes the 'free' pawn.",
                          "12": "The pin is fake: Black gives up the queen!", "13": "White takes the queen…",
                          "14": "…and this check wins it back.", "18": "Black is a full piece up."}},
            {"type": "play", "side": "black", "moves": "d4 d5 c4 e6 Nc3 Nf6 Bg5 Nbd7 cxd5 exd5 Nxd5 Nxd5 Bxd8 Bb4+ Qd2 Bxd2+ Kxd2 Kxd8",
             "intro": "Play Black and win the piece."},
        ],
    },
    {
        "id": "trap_noahs_ark", "group": "traps", "title": "Noah's Ark Trap", "opening": "ruy", "side": "black",
        "summary": "Trap White's bishop on b3 with ...c5 and ...c4 in the Ruy Lopez.",
        "steps": [
            {"type": "walk", "orientation": "black", "moves": "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 d6 d4 b5 Bb3 Nxd4 Nxd4 exd4 Qxd4 c5 Qd5 Be6 Qc6+ Bd7 Qd5 c4",
             "comments": {"15": "Natural recapture — and the mistake.", "16": "Gains time on the queen.",
                          "18": "Hits the queen again.", "22": "The bishop on b3 is trapped: a 'Noah's Ark' of pawns."}},
            {"type": "play", "side": "black", "moves": "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 d6 d4 b5 Bb3 Nxd4 Nxd4 exd4 Qxd4 c5 Qd5 Be6 Qc6+ Bd7 Qd5 c4",
             "intro": "Play Black and trap the bishop."},
        ],
    },
    {
        "id": "trap_siberian", "group": "traps", "title": "Siberian Trap", "opening": "sicilian", "side": "black",
        "summary": "In the Smith-Morra Gambit: ...Nd4! wins White's queen or mates.",
        "steps": [
            {"type": "walk", "orientation": "black", "moves": "e4 c5 d4 cxd4 c3 dxc3 Nxc3 Nc6 Nf3 e6 Bc4 Qc7 O-O Nf6 Qe2 Ng4 h3 Nd4",
             "comments": {"16": "Eyeing h2 together with the queen.", "17": "Kicking the knight — a blunder.",
                          "18": "Attacks the queen; if it moves, ...Qh2# follows."}},
            {"type": "play", "side": "black", "moves": "e4 c5 d4 cxd4 c3 dxc3 Nxc3 Nc6 Nf3 e6 Bc4 Qc7 O-O Nf6 Qe2 Ng4 h3 Nd4",
             "intro": "Play Black up to the winning ...Nd4!"},
        ],
    },
    {
        "id": "trap_mortimer", "group": "traps", "title": "Mortimer Trap", "opening": "ruy", "side": "black",
        "summary": "A quiet Berlin move baits White into losing a knight.",
        "steps": [
            {"type": "walk", "orientation": "black", "moves": "e4 e5 Nf3 Nc6 Bb5 Nf6 d3 Ne7 Nxe5 c6 Ba4 Qa5+",
             "comments": {"8": "Looks clumsy and leaves e5 'hanging'…", "9": "White takes it.",
                          "10": "Attacks the bishop.", "12": "Fork! Check plus the knight on e5."}},
            {"type": "play", "side": "black", "moves": "e4 e5 Nf3 Nc6 Bb5 Nf6 d3 Ne7 Nxe5 c6 Ba4 Qa5+",
             "intro": "Play Black and win the knight."},
        ],
    },
    {
        "id": "trap_scholars", "group": "traps", "title": "Stopping Scholar's Mate", "opening": "e5", "side": "black", "goal": "equal",
        "summary": "The most common beginner attack — and the calm way to refute it.",
        "steps": [
            {"type": "walk", "orientation": "black", "moves": "e4 e5 Bc4 Nc6 Qh5 g6 Qf3 Nf6",
             "comments": {"5": "Threatens Qxf7#.", "6": "Blocks the attack and hits the queen.", "7": "Threatens f7 again…",
                          "8": "…and Nf6 shuts the door while developing. Black is comfortable; White's queen just wasted time."}},
            {"type": "text", "text": "Against Qh5, never play ...Nf6?? (Qxf7#). Defend e5 and f7, then develop with tempo on the queen."},
            {"type": "play", "side": "black", "moves": "e4 e5 Bc4 Nc6 Qh5 g6 Qf3 Nf6",
             "intro": "Play Black and refute the early queen attack."},
        ],
    },
    # ------------------------------------------------------------ middlegame
    {
        "id": "mg_queen_trade", "group": "middlegame", "title": "When to trade queens",
        "summary": "Trade when ahead or under attack; keep them when attacking or behind.",
        "steps": [
            {"type": "text", "text": "Trading queens changes the whole game. Ask one question: **who wants a quieter game?**"},
            {"type": "text", "text": "**Trade when you're ahead in material.** Fewer pieces means your extra material counts for more "
                                     "and your opponent's counterplay disappears.",
             "fen": "3q1rk1/ppp2ppp/8/8/8/8/PPP2PPP/R2Q1RK1 w - - 0 1", "arrows": ["d1d8"]},
            {"type": "text", "text": "**Trade when their queen leads an attack on your king.** Offering a trade often kills the attack."},
            {"type": "text", "text": "**Keep queens when you are attacking or when you're behind** — the queen is your best piece "
                                     "for creating threats and swindles."},
            {"type": "judgment", "kind": "queen", "count": 4,
             "intro": "Positions from your own games where a queen trade was possible. Trade or keep?"},
        ],
    },
    {
        "id": "mg_piece_trades", "group": "middlegame", "title": "When to trade pieces",
        "summary": "Trade your bad pieces and their good ones; the cramped side wants trades.",
        "steps": [
            {"type": "text", "text": "Every trade should **improve your position**. Good reasons to trade:"},
            {"type": "text", "text": "• You're ahead in material (simplify!)\n• It removes their best attacker or defender\n"
                                     "• It gets rid of your worst piece (e.g. a bad bishop)\n• You have less space — trades relieve a cramped position"},
            {"type": "text", "text": "Reasons **not** to trade: you have more space, you're attacking, or the trade gives them an "
                                     "open file, a passed pawn or the bishop pair."},
            {"type": "judgment", "kind": "minor", "count": 4,
             "intro": "From your games: a piece trade was on offer. Was it a good idea?"},
        ],
    },
    {
        "id": "mg_rook_trades", "group": "middlegame", "title": "Rooks, open files and trades",
        "summary": "Rooks belong on open files; trade rooks to blunt their counterplay.",
        "steps": [
            {"type": "text", "text": "Rooks need **open files**. Put a rook on the file with no pawns — then aim for the 7th rank."},
            {"type": "text", "text": "If the opponent controls the only open file, **contest it** with your own rook and offer a trade."},
            {"type": "judgment", "kind": "rook", "count": 4, "intro": "From your games: trade the rooks or keep them?"},
        ],
    },
    {
        "id": "mg_plan", "group": "middlegame", "title": "What to do after the opening",
        "summary": "Find the plan: improve your worst piece, target weaknesses, use pawn breaks.",
        "steps": [
            {"type": "text", "text": "When nothing is happening, use this checklist:\n1. **Safety:** any threats against me?\n"
                                     "2. **Worst piece:** which piece does the least? Improve it.\n3. **Targets:** weak pawns, weak squares, the king.\n"
                                     "4. **Pawn breaks:** which pawn move opens lines for my pieces?"},
            {"type": "text", "text": "Typical plans: rooks to open files, knights to outposts (squares no pawn can attack), "
                                     "a pawn break where you have more space, or a minority attack on the queenside."},
            {"type": "puzzles", "theme": "quietMove", "count": 5},
        ],
    },
    # --------------------------------------------------------------- defense
    {
        "id": "def_save", "group": "defense", "title": "Turning losses into draws",
        "summary": "Perpetual check, stalemate tricks, fortresses and opposite-colored bishops.",
        "steps": [
            {"type": "text", "text": "Being worse is not lost. Strong players **keep looking for resources**: checks, stalemates, "
                                     "fortresses and trades into drawn endgames."},
            {"type": "text", "text": "**Perpetual check:** if their king can't escape your checks, it's a draw — even a rook down."},
            {"type": "text", "text": "**Stalemate tricks:** with few pieces left, try to leave your king with no moves and sacrifice "
                                     "everything else."},
            {"type": "text", "text": "**Drawn endgames to aim for:** opposite-colored bishops, rook pawn + wrong bishop, "
                                     "and many rook endings a pawn down. Trade into them!"},
            {"type": "text", "text": "**Practical tips:** keep pieces on when you're worse (more chances for mistakes), avoid passive "
                                     "defense, and make every move ask a question."},
            {"type": "puzzles", "theme": "equality", "count": 6},
        ],
    },
    {
        "id": "def_defending", "group": "defense", "title": "Defending under attack",
        "summary": "Find the defensive move: block, trade the attacker, counter-attack.",
        "steps": [
            {"type": "text", "text": "When attacked, check in order: **can I trade the attacker? can I block? can I counter-attack "
                                     "with check?** Only then retreat."},
            {"type": "puzzles", "theme": "defensiveMove", "count": 6},
        ],
    },
]

from .opening_lessons import OPENING_LESSONS  # noqa: E402  (Phase 7c opening school)
from .opening_lessons_more import MORE_OPENING_LESSONS  # noqa: E402
from .middlegame_lessons import MIDDLEGAME_LESSONS  # noqa: E402  (Phase 7d)

LESSONS += OPENING_LESSONS + MORE_OPENING_LESSONS + MIDDLEGAME_LESSONS
LESSON_BY_ID = {x["id"]: x for x in LESSONS}
