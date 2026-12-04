"""Phase 7c (complete) — lessons for the remaining openings in your repertoire (docs/CURRICULUM.md §8).

Same format as lessons.py. Every line is checked by `python -m scripts.validate_lessons`; trap lessons must
really win (engine +2 or mate). Engine evaluations quoted in the text were measured with Stockfish 19.
"""

from __future__ import annotations

MORE_OPENING_LESSONS: list[dict] = [
    # ------------------------------------------------------------------ White vs the Philidor
    {
        "id": "op_philidor_ideas", "group": "openings", "title": "Beating the Philidor: 3.d4!", "opening": "philidor",
        "side": "white",
        "summary": "Take the centre with 3.d4, develop with Nc3 and Bc4, and punish the slow ...Be7 setups on f7.",
        "steps": [
            {"type": "text", "text": "Against **2...d6** (the Philidor) play **3.d4!** at once. Black either gives up the centre "
                                     "with ...exd4, or keeps it with ...Nd7/...Nf6 — and then **f7 is weak** for a long time.",
             "moves": "e4 e5 Nf3 d6 d4", "arrows": ["d4e5"]},
            {"type": "walk", "orientation": "white", "moves": "e4 e5 Nf3 d6 d4 exd4 Nxd4 Nf6 Nc3 Be7 Bc4 O-O O-O",
             "comments": {"5": "Challenge the centre.", "6": "Black gives up the centre.", "7": "Recapture: a knight in the middle.",
                          "11": "The bishop aims at f7 again.", "13": "You have more space and easy development: f4, Qf3 "
                                                                         "or Bg5 come next, with a kingside attack."}},
            {"type": "walk", "orientation": "white", "moves": "e4 e5 Nf3 d6 d4 Nf6 Nc3 Nbd7 Bc4 Be7 O-O O-O Re1 c6 a4",
             "comments": {"6": "The Lion: Black keeps the e5-pawn.", "9": "Bc4 — f7 is the target.", "13": "Re1 supports e4 and "
                          "prepares Bf1 or a4.", "15": "a4 stops ...b5 and keeps your bishop on c4."}},
            {"type": "play", "side": "white", "moves": "e4 e5 Nf3 d6 d4 exd4 Nxd4 Nf6 Nc3 Be7 Bc4 O-O O-O",
             "intro": "Your turn: play White's moves against the Philidor."},
        ],
    },
    {
        "id": "trap_philidor_qd5", "group": "traps", "title": "Philidor trap: 6.Qd5!", "opening": "philidor", "side": "white",
        "summary": "After 3...Nd7 4.Bc4 Be7? 5.dxe5 dxe5 6.Qd5! threatens mate on f7 and wins material.",
        "steps": [
            {"type": "walk", "orientation": "white", "moves": "e4 e5 Nf3 d6 d4 Nd7 Bc4 Be7 dxe5 dxe5 Qd5 Nh6 Bxh6",
             "comments": {"8": "A natural move — and a mistake.", "9": "Open the d-file…", "10": "…Black recaptures.",
                          "11": "Qd5! Mate on f7 is threatened.", "12": "The only defence…", "13": "…and the knight falls. "
                          "If ...gxh6, Black's kingside is wrecked and you're winning."}},
            {"type": "play", "side": "white", "moves": "e4 e5 Nf3 d6 d4 Nd7 Bc4 Be7 dxe5 dxe5 Qd5 Nh6 Bxh6",
             "intro": "Spring the trap yourself."},
        ],
    },
    # ------------------------------------------------------------------ Smith-Morra
    {
        "id": "op_smith_morra_ideas", "group": "openings", "title": "Smith-Morra Gambit: a pawn for the attack", "opening": "sicilian",
        "side": "white",
        "summary": "1.e4 c5 2.d4 cxd4 3.c3: open lines, fast development, rooks on c1 and d1.",
        "steps": [
            {"type": "text", "text": "**The Smith-Morra** gives a pawn to get **open c- and d-files** and **fast development**. "
                                     "The setup: Nc3, Nf3, Bc4, O-O, Qe2, Rd1 — then **e5** or **Nd5** breaks. "
                                     "With best play it's about equal (Stockfish: −0.2), but Black must know a lot.",
             "moves": "e4 c5 d4 cxd4 c3 dxc3 Nxc3", "arrows": ["f1c4", "d1d8"]},
            {"type": "walk", "orientation": "white", "moves": "e4 c5 d4 cxd4 c3 dxc3 Nxc3 Nc6 Nf3 d6 Bc4 e6 O-O Nf6 Qe2 Be7 Rd1 e5 h3",
             "comments": {"5": "The gambit.", "7": "A lead in development already.", "11": "Bc4 aims at e6 and f7.",
                          "15": "Qe2 and Rd1: the queen and rook line up on the open files.",
                          "18": "Black closes the centre…", "19": "…h3 stops ...Bg4; next Be3, Rac1 and Nd5."}},
            {"type": "text", "text": "**If Black declines with 3...Nf6**, push **4.e5 Nd5 5.cxd4**: a big centre for free. "
                                     "**If 3...d3**, take with **4.Bxd3** — you're developed and Black has nothing extra. "
                                     "**And never fall for the Siberian trap** (…Nd4 and …Qc7-c2 ideas): see the trap lesson.",
             "moves": "e4 c5 d4 cxd4 c3 Nf6 e5 Nd5 cxd4"},
            {"type": "play", "side": "white", "moves": "e4 c5 d4 cxd4 c3 dxc3 Nxc3 Nc6 Nf3 d6 Bc4 e6 O-O Nf6 Qe2 Be7 Rd1",
             "intro": "Your turn: play the Smith-Morra setup."},
        ],
    },
    # ------------------------------------------------------------------ London + Jobava (second weapon)
    {
        "id": "op_london_ideas", "group": "openings", "title": "London System — and the Jobava London", "opening": "london",
        "side": "white",
        "summary": "Bf4, e3, Bd3, Nbd2 against anything — then Ne5 and a kingside attack; or Nc3 + Bf4 for the sharp Jobava.",
        "steps": [
            {"type": "text", "text": "**The London** is a setup: **d4, Bf4, e3, Nf3, Bd3, Nbd2, c3** — almost the same moves "
                                     "against everything. It is quiet only if you let it be: the attacking plan is **Ne5**, "
                                     "**Qf3/Qh5** and a **g4-g5** or **h4-h5** pawn storm.",
             "moves": "d4 d5 Bf4 Nf6 e3 e6 Nd2 c5 c3 Nc6 Ngf3 Bd6 Bg3 O-O Bd3", "arrows": ["f3e5"]},
            {"type": "walk", "orientation": "white", "moves": "d4 d5 Bf4 Nf6 e3 e6 Nd2 c5 c3 Nc6 Ngf3 Bd6 Bg3 O-O Bd3 b6 Ne5",
             "comments": {"3": "The London bishop — outside the pawn chain.", "9": "c3 keeps the centre solid.",
                          "13": "Bg3 keeps the bishop pair.", "15": "Bd3 aims at h7.", "17": "Ne5: the outpost, and the start "
                          "of the attack (f4, Qf3, g4)."}},
            {"type": "text", "text": "**The Jobava London: 2.Nc3 and Bf4** — sharp and unusual. The knight supports **e4** and "
                                     "**Nb5** jumps toward c7. **The Nb5 trick:** if Black grabs b2 with the queen, Nb5! "
                                     "threatens Nc7+ (Stockfish +1.5).",
             "moves": "d4 d5 Bf4 c5 e3 Qb6 Nc3 Qxb2 Nb5", "arrows": ["b5c7"]},
            {"type": "walk", "orientation": "white", "moves": "d4 d5 Nc3 Nf6 Bf4 e6 e3 Bb4 Nge2",
             "comments": {"3": "The Jobava move order.", "5": "Bf4 — London bishop, but with the knight on c3.",
                          "8": "The pin…", "9": "…Nge2 defends c3 and keeps everything flexible."}},
            {"type": "play", "side": "white", "moves": "d4 d5 Bf4 Nf6 e3 e6 Nd2 c5 c3 Nc6 Ngf3 Bd6 Bg3 O-O Bd3 b6 Ne5",
             "intro": "Your turn: play the London setup."},
        ],
    },
    # ------------------------------------------------------------------ Evans Gambit (second weapon)
    {
        "id": "op_evans_ideas", "group": "openings", "title": "Evans Gambit: the attacking Italian", "opening": "italian",
        "side": "white",
        "summary": "4.b4! gives a pawn to win time for c3 and d4 — then everything aims at Black's king.",
        "steps": [
            {"type": "text", "text": "**The Evans Gambit (4.b4)** was the favourite of the 19th-century attackers. The b-pawn "
                                     "deflects the c5-bishop, so **c3 and d4 come with tempo**. Objectively about equal "
                                     "(Stockfish −0.1) — and Black must defend very precisely.",
             "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 b4", "arrows": ["b4c5"]},
            {"type": "walk", "orientation": "white", "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Ba5 d4 exd4 O-O",
             "comments": {"7": "The gambit.", "9": "c3 hits the bishop — with tempo.", "11": "d4 — the big centre.",
                          "13": "Castle and don't rush to take back: Qb3 (hitting f7), Ba3 and e5 are coming."}},
            {"type": "text", "text": "**If Black declines with 4...Bb6**, play **5.a4 a6 6.Nc3** — you gained space for free. "
                                     "Study the **Evergreen Game** in the model-games library: an Evans Gambit with a mating "
                                     "finish that has been admired since 1852.",
             "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bb6 a4 a6 Nc3"},
            {"type": "play", "side": "white", "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Ba5 d4 exd4 O-O",
             "intro": "Your turn: play the Evans Gambit."},
        ],
    },
    # ------------------------------------------------------------------ French Advance + Milner-Barry
    {
        "id": "op_french_adv_ideas", "group": "openings", "title": "French Advance and the Milner-Barry Gambit", "opening": "french",
        "side": "white",
        "summary": "3.e5 grabs space; the Milner-Barry gives the d4-pawn for a kingside attack.",
        "steps": [
            {"type": "text", "text": "**3.e5** locks the centre and cramps Black's kingside. Black attacks your chain with "
                                     "**...c5** and **...Qb6**. Your attacking idea is the **Milner-Barry Gambit**: give the "
                                     "d4-pawn with **O-O and Nc3** and attack the king (Stockfish −0.8 — a real gambit, "
                                     "dangerous in practice).",
             "moves": "e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Qb6", "arrows": ["b6b2"]},
            {"type": "walk", "orientation": "white", "moves": "e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Qb6 Bd3 cxd4 cxd4 Bd7 O-O Nxd4 Nxd4 Qxd4 Nc3",
             "comments": {"5": "The Advance.", "11": "Bd3 offers the d4-pawn.", "15": "Castle — the gambit.",
                          "18": "Black takes the pawn…", "19": "…Nc3: Nb5, Qe2 and Bxh7+ ideas follow."}},
            {"type": "text", "text": "**The safer main line**: 6.Be2 against ...Bd7 setups, then O-O and Na3-c2. Choose the "
                                     "gambit when you want a fight.",
             "moves": "e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Bd7 Be2 Nge7 O-O"},
            {"type": "play", "side": "white", "moves": "e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Qb6 Bd3 cxd4 cxd4 Bd7 O-O Nxd4 Nxd4 Qxd4 Nc3",
             "intro": "Your turn: play the Milner-Barry Gambit."},
        ],
    },
    # ------------------------------------------------------------------ White vs the Caro-Kann: Fantasy
    {
        "id": "op_fantasy_ideas", "group": "openings", "title": "Against the Caro-Kann: the Fantasy (3.f3)", "opening": "caro",
        "side": "white",
        "summary": "3.f3 keeps the centre and prepares e5 or a fast f4 — Caro-Kann players hate it.",
        "steps": [
            {"type": "text", "text": "**3.f3** supports e4 so you keep a full centre. If Black takes on e4, **fxe4** opens the "
                                     "**f-file** for your rook — perfect for attacking play.",
             "moves": "e4 c6 d4 d5 f3", "arrows": ["f3e4"]},
            {"type": "walk", "orientation": "white", "moves": "e4 c6 d4 d5 f3 dxe4 fxe4 e5 Nf3 exd4 Bc4",
             "comments": {"6": "Black takes…", "7": "…and the f-file is half-open.", "8": "Black strikes back in the centre.",
                          "11": "Bc4 aims at f7 — with the f-file, that's two attackers on Black's weakest square."}},
            {"type": "text", "text": "**Against 3...e6** play **4.Nc3 Bb4 5.Bf4** and Qd3/O-O-O. **Against 3...g6** play **Nc3, Be3, "
                                     "Qd2** — the same attacking setup as the 150 Attack.",
             "moves": "e4 c6 d4 d5 f3 e6 Nc3 Bb4 Bf4 Ne7 Qd3"},
            {"type": "play", "side": "white", "moves": "e4 c6 d4 d5 f3 dxe4 fxe4 e5 Nf3 exd4 Bc4",
             "intro": "Your turn: play the Fantasy Variation."},
        ],
    },
    # ------------------------------------------------------------------ Vienna Gambit (second weapon)
    {
        "id": "op_vienna_ideas", "group": "openings", "title": "Vienna Gambit: f4 and the open f-file", "opening": "vienna",
        "side": "white",
        "summary": "1.e4 e5 2.Nc3 and 3.f4 — a King's Gambit with the knight already out.",
        "steps": [
            {"type": "text", "text": "**The Vienna Gambit** (2.Nc3 then f4) is a safer King's Gambit: the knight on c3 already "
                                     "guards e4. After fxe5 you get **space and the f-file**; your pieces go to f3, d3 and "
                                     "the attack follows.",
             "moves": "e4 e5 Nc3 Nf6 f4", "arrows": ["f4e5"]},
            {"type": "walk", "orientation": "white", "moves": "e4 e5 Nc3 Nf6 f4 d5 fxe5 Nxe4 Nf3 Be7 d4 O-O Bd3 f5",
             "comments": {"5": "The gambit.", "6": "The best answer: hit back in the centre.", "7": "Take with the pawn: space.",
                          "9": "Develop.", "11": "d4 — a big centre.", "13": "Bd3 eyes h7 and e4.",
                          "14": "Black must support the knight. Next: O-O, c4 or Ng5 ideas."}},
            {"type": "text", "text": "**If 3...exf4**, push **4.e5!** — the knight must retreat. **Against 2...Nc6**, play **3.Bc4** "
                                     "(not 3.f4, which Stockfish rates −1.4) and f4 later.",
             "moves": "e4 e5 Nc3 Nf6 f4 exf4 e5 Ng8 Nf3 d6 d4"},
            {"type": "play", "side": "white", "moves": "e4 e5 Nc3 Nf6 f4 d5 fxe5 Nxe4 Nf3 Be7 d4 O-O Bd3",
             "intro": "Your turn: play the Vienna Gambit."},
        ],
    },
    # ------------------------------------------------------------------ 150 Attack vs Pirc / Modern
    {
        "id": "op_pirc150_ideas", "group": "openings", "title": "The 150 Attack: Be3, Qd2, h4-h5", "opening": "pirc",
        "side": "white",
        "summary": "Trade the g7-bishop with Bh6 and storm the h-file — a direct plan against the Pirc and Modern.",
        "steps": [
            {"type": "text", "text": "Against **...d6 and ...g6** set up **Nc3, Be3, Qd2, f3** — then **Bh6** to trade Black's "
                                     "best defender and **h4-h5** to open the h-file. Simple, direct, and loved by attackers.",
             "moves": "e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2", "arrows": ["e3h6", "h2h4"]},
            {"type": "walk", "orientation": "white", "moves": "e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2 O-O O-O-O c6 Bh6",
             "comments": {"9": "Queen and bishop on the c1-h6 diagonal.", "10": "Black castles into the attack.",
                          "11": "Castle long — the race is on.", "13": "Bh6: trade the fianchetto bishop. Next h4-h5 and "
                                                                          "the h-file opens."}},
            {"type": "walk", "orientation": "white", "moves": "e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2 c6 f3 b5 h4 h5 Nh3",
             "comments": {"12": "Black plans queenside play…", "13": "…h4 anyway!", "14": "Black stops h5.",
                          "15": "Nh3-g5: the knight joins the attack."}},
            {"type": "play", "side": "white", "moves": "e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2 O-O O-O-O c6 Bh6",
             "intro": "Your turn: play the 150 Attack."},
        ],
    },
    # ------------------------------------------------------------------ vs the Scandinavian
    {
        "id": "op_scandi_ideas", "group": "openings", "title": "Against the Scandinavian: gain time on the queen", "opening": "scandi",
        "side": "white",
        "summary": "3.Nc3 hits the queen; develop with tempo, Bc4 and Bd2 — and watch for queen traps.",
        "steps": [
            {"type": "text", "text": "After **2...Qxd5 3.Nc3** the queen must move again — you're ahead in development. "
                                     "Put your pieces on **d4, Nf3, Bc4, Bd2** and look for **Nd5/Nb5** jumps that hit the "
                                     "queen.",
             "moves": "e4 d5 exd5 Qxd5 Nc3", "arrows": ["c3d5"]},
            {"type": "walk", "orientation": "white", "moves": "e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6 Nf3 c6 Bc4 Bf5 Bd2 e6 Qe2",
             "comments": {"6": "The main square for the queen.", "11": "Bc4 — active.", "13": "Bd2: now Nd5 would hit the queen.",
                          "15": "Qe2 and O-O-O next: a lead in development (Stockfish +0.5)."}},
            {"type": "text", "text": "**Against 3...Qd6** or **3...Qd8**: d4, Nf3, Be3/Bc4 — same plan. **Against 2...Nf6**: "
                                     "**3.d4 Nxd5 4.Nf3 g6 5.c4 Nb6 6.Nc3** — a big centre for free.",
             "moves": "e4 d5 exd5 Nf6 d4 Nxd5 Nf3 g6 c4 Nb6 Nc3"},
            {"type": "play", "side": "white", "moves": "e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6 Nf3 c6 Bc4 Bf5 Bd2 e6 Qe2",
             "intro": "Your turn: play against the Scandinavian."},
        ],
    },
    # ------------------------------------------------------------------ Sicilian Dragon (second weapon, Black)
    {
        "id": "op_dragon_ideas", "group": "openings", "title": "Sicilian Dragon: the race and ...Rxc3", "opening": "sicilian",
        "side": "black",
        "summary": "...g6 and ...Bg7 down the long diagonal, ...Rc8 on the open file, and the exchange sacrifice on c3.",
        "steps": [
            {"type": "text", "text": "**The Dragon**: your bishop on g7 is a monster on the long diagonal. Against the **Yugoslav "
                                     "Attack** (Be3, f3, Qd2, O-O-O, h4-h5) both sides attack — **speed is everything**. "
                                     "Your plan: **...Rc8, ...Ne5-c4**, and the famous **...Rxc3!** exchange sacrifice that "
                                     "rips open White's king.",
             "moves": "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6", "arrows": ["f8g7"]},
            {"type": "walk", "orientation": "black",
             "moves": "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7 f3 O-O Qd2 Nc6 Bc4 Bd7 O-O-O Rc8 Bb3 Ne5 h4 h5",
             "comments": {"10": "The Dragon.", "16": "Develop and castle.", "20": "...Rc8: the rook on the open c-file.",
                          "22": "...Ne5 heading for c4.", "24": "...h5! (the Soltis): slow White's h-pawn storm. Now ...Nc4 and "
                          "...Rxc3 ideas."}},
            {"type": "text", "text": "**Against quiet lines (6.Be2)**: castle, ...Nc6, ...Be6 and ...d5. **Against 2.c3 (Alapin)**: "
                                     "2...Nf6. **Against 3.Bb5+**: 3...Bd7 and trade bishops.",
             "moves": "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be2 Bg7 O-O O-O Be3 Nc6 Nb3 Be6"},
            {"type": "play", "side": "black",
             "moves": "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7 f3 O-O Qd2 Nc6 Bc4 Bd7 O-O-O Rc8 Bb3 Ne5 h4 h5",
             "intro": "Your turn: play Black's moves in the Yugoslav Dragon."},
        ],
    },
    # ------------------------------------------------------------------ Caro-Kann: Bronstein-Larsen (second weapon)
    {
        "id": "op_bronstein_ideas", "group": "openings", "title": "Caro-Kann: Bronstein-Larsen (4...Nf6 5.Nxf6+ gxf6)",
        "opening": "caro", "side": "black",
        "summary": "Wreck your own pawns for open lines: the g-file belongs to your rook.",
        "steps": [
            {"type": "text", "text": "**The Bronstein-Larsen** recaptures **away from the centre**: ...gxf6 opens the **g-file** "
                                     "for your rook, aimed at White's castled king. It's **risky** — Stockfish gives White "
                                     "about +1 — so use it as a surprise weapon, not every game.",
             "moves": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6 Nxf6+ gxf6", "arrows": ["h8g8"]},
            {"type": "walk", "orientation": "black", "moves": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6 Nxf6+ gxf6 Nf3 Bg4 Be2 e6 O-O Bd6",
             "comments": {"10": "The point: the g-file is open.", "12": "Pin the knight.", "14": "Solid centre.",
                          "16": "Next ...Qc7, ...O-O-O and ...Rhg8 — every heavy piece against White's king."}},
            {"type": "walk", "orientation": "black", "moves": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6 Qd3 e5 dxe5 Qa5+ Bd2 Qxe5 O-O-O Nxe4 Qd8+ Kxd8 Bg5+ Kc7 Bd8#",
             "comments": {"9": "A tricky try — don't relax.", "10": "Natural, but it loses (Réti–Tartakower, 1910).",
                          "16": "Black grabs the knight…", "17": "…and the queen sacrifice!", "21": "Mate. The lesson: with your "
                          "king still in the centre, check every White check and sacrifice before grabbing material."}},
            {"type": "play", "side": "black", "moves": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6 Nxf6+ gxf6 Nf3 Bg4 Be2 e6 O-O Bd6",
             "intro": "Your turn: play the Bronstein-Larsen."},
        ],
    },
]
