"""Phase 7c opening-school lessons, in the same format as lessons.py (text / walk / play steps).

Every line here is checked by `python -m scripts.validate_lessons` (legal SAN; traps must really win).
The repertoire lines and sparring positions for each opening unit live in curriculum.py.
"""

from __future__ import annotations

OPENING_LESSONS: list[dict] = [
    # ------------------------------------------------------------------ Italian (White)
    {
        "id": "op_italian_ideas", "group": "openings", "title": "Italian Game: the attacking plan", "opening": "italian",
        "side": "white",
        "summary": "Aim at f7, build a big centre with c3 + d4, and sacrifice when Black is slow — the Møller Attack.",
        "steps": [
            {"type": "text", "text": "**The Italian is an attacking opening.** Your bishop on c4 aims at **f7** — the one square "
                                     "only Black's king defends. The plan is simple: **c3 and d4** to build a big centre, then "
                                     "open lines toward the king.",
             "moves": "e4 e5 Nf3 Nc6 Bc4", "arrows": ["c4f7"]},
            {"type": "walk", "orientation": "white",
             "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 cxd4 Bb4+ Nc3 Nxe4 O-O Bxc3 d5",
             "comments": {"5": "The bishop eyes f7.", "7": "c3 prepares d4 — the big centre.", "9": "Strike in the centre.",
                          "12": "Black checks. Most players block quietly with Bd2…",
                          "13": "…but Tal would play Nc3! — giving up the e4-pawn for speed.",
                          "14": "Black takes the pawn.", "15": "Castle and ignore the threat on c3.",
                          "16": "Black grabs more material…",
                          "17": "d5! The Møller Attack: the pawn hits the knight and opens lines toward Black's king. "
                                "With perfect defence it's about equal — but Black must find exact moves, and most don't."}},
            {"type": "text", "text": "**If Black plays the quieter 4...d6**, you still play **d4**. After the trades you have the "
                                     "centre and fast development — castle, then **Re1, Bg5 and e5** to attack.",
             "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 d6 d4 exd4 cxd4 Bb6 Nc3 Nf6 O-O O-O"},
            {"type": "play", "side": "white", "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 cxd4 Bb4+ Nc3 Nxe4 O-O Bxc3 d5",
             "intro": "Your turn: play White's moves all the way to the Møller Attack."},
        ],
    },
    {
        "id": "op_fried_liver", "group": "openings", "title": "Two Knights: 4.Ng5 and the Fried Liver", "opening": "italian",
        "side": "white",
        "summary": "Against 3...Nf6, attack f7 at once. If Black recaptures on d5 with the knight, sacrifice on f7.",
        "steps": [
            {"type": "text", "text": "After **3...Nf6** Black attacks your e4-pawn. **4.Ng5!** hits f7 a second time, so Black "
                                     "must answer **4...d5**. After **5.exd5**, the natural **5...Nxd5?** walks into the "
                                     "**Fried Liver Attack**.",
             "moves": "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5", "arrows": ["g5f7", "c4f7"]},
            {"type": "walk", "orientation": "white", "moves": "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5 Nxf7 Kxf7 Qf3+ Ke6 Nc3",
             "comments": {"7": "Two attackers on f7.", "8": "Forced: block the bishop.", "10": "The mistake — the knight is now loose.",
                          "11": "Sacrifice! Knight takes f7.", "12": "Black must take.", "13": "Check, and the d5-knight is pinned.",
                          "14": "The king has to come forward to defend d5.",
                          "15": "Bring everything to d5. Black's king is in the centre — your attack is worth far more than the knight."}},
            {"type": "text", "text": "**The correct defence is 5...Na5!** Then play **6.Bb5+ c6 7.dxc6 bxc6 8.Be2**: you keep the "
                                     "extra pawn and Black has activity for it. **Beware 4...Bc5!? (the Traxler):** after "
                                     "5.Nxf7? Bxf2+! Black attacks your king. The safe, strong answer is **5.Bxf7+!**",
             "moves": "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 Bb5+ c6 dxc6 bxc6 Be2"},
            {"type": "play", "side": "white", "moves": "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5 Nxf7 Kxf7 Qf3+ Ke6 Nc3",
             "intro": "Your turn: play the Fried Liver Attack."},
        ],
    },
    # ------------------------------------------------------------------ Caro-Kann (Black)
    {
        "id": "op_caro_ideas", "group": "openings", "title": "Caro-Kann: solid centre, active bishop", "opening": "caro",
        "side": "black",
        "summary": "...c6 and ...d5, the light-squared bishop out before ...e6, and counter-attacks with ...c5.",
        "steps": [
            {"type": "text", "text": "**The Caro-Kann** prepares ...d5 with ...c6, so your centre is rock-solid — and unlike the "
                                     "French, your light-squared bishop gets out **before** ...e6. Solid doesn't mean passive: "
                                     "you counter-attack with **...c5**, and later (Bronstein-Larsen) with open lines toward "
                                     "White's king.",
             "moves": "e4 c6 d4 d5", "arrows": ["d5e4"]},
            {"type": "walk", "orientation": "black",
             "moves": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5 Ng3 Bg6 h4 h6 Nf3 Nd7 h5 Bh7 Bd3 Bxd3 Qxd3 e6 Bd2 Ngf6 O-O-O Be7",
             "comments": {"2": "Prepare ...d5.", "4": "Challenge the centre.", "6": "Take on e4…",
                          "8": "…and the point: the bishop comes out before ...e6.", "10": "Stay on the diagonal.",
                          "12": "Give the bishop a home on h7.", "14": "Develop — and keep ...Ngf6 for later (see the trap lesson).",
                          "20": "Now ...e6: the bishop is already outside the pawn chain.",
                          "24": "Solid and ready: castle, then ...c5 or ...Qa5 to attack White's king on the queenside."}},
            {"type": "text", "text": "**Against the Advance (3.e5)**: bishop out with 3...Bf5, then **...e6 and ...c5!**, hitting "
                                     "the head of White's pawn chain.",
             "moves": "e4 c6 d4 d5 e5 Bf5 Nf3 e6 Be2 c5", "arrows": ["c5d4"]},
            {"type": "text", "text": "**Against the Exchange (3.exd5 cxd5 4.Bd3)**: ...Nc6, ...Qc7 and ...Bg4. **Against the "
                                     "Panov (4.c4)**: ...Nf6, ...e6 and ...Bb4 — pressure on e4 and c3.",
             "moves": "e4 c6 d4 d5 exd5 cxd5 Bd3 Nc6 c3 Qc7 Ne2 Bg4"},
            {"type": "text", "text": "**Against the Fantasy (3.f3)**: 3...e6 and ...Bb4 pins the knight and hits e4. "
                                     "**Against 2.Nc3 and 3.Nf3**: 3...Bg4 and trade on f3.",
             "moves": "e4 c6 d4 d5 f3 e6 Nc3 Bb4", "arrows": ["b4c3"]},
            {"type": "play", "side": "black",
             "moves": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5 Ng3 Bg6 h4 h6 Nf3 Nd7 h5 Bh7 Bd3 Bxd3 Qxd3 e6",
             "intro": "Your turn: play Black's moves in the Classical Caro-Kann."},
        ],
    },
    {
        "id": "trap_caro_smothered", "group": "traps", "title": "Caro-Kann: the smothered mate to avoid", "opening": "caro",
        "side": "white",
        "summary": "With White's queen on e2, ...Ngf6?? allows Nd6 mate. Know it so it never happens to you.",
        "steps": [
            {"type": "walk", "orientation": "black", "moves": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nd7 Qe2 Ngf6 Nd6#",
             "comments": {"8": "A normal Caro-Kann move…", "9": "…White sets a trap: the queen lines up on the e-file.",
                          "10": "The natural move — and a blunder.",
                          "11": "Mate! The e7-pawn is pinned to the king, so it can't take the knight."}},
            {"type": "text", "text": "**The lesson:** in the ...Nd7 lines, play **...Bf5 first** (as in the main line), or answer "
                                     "Qe2 with ...Ndf6. Always check what a piece on d6 would do when White's queen is on e2."},
        ],
    },
    # ------------------------------------------------------------------ King's Indian setup (Black)
    {
        "id": "op_kid_ideas", "group": "openings", "title": "King's Indian setup: one system, a kingside storm", "opening": "kid",
        "side": "black",
        "summary": "...Nf6, ...g6, ...Bg7, ...O-O, ...d6 against almost anything — then ...e5 and the pawn storm.",
        "steps": [
            {"type": "text", "text": "**The King's Indian setup** is the simple system you asked for: **...Nf6, ...g6, ...Bg7, "
                                     "...O-O, ...d6** against 1.d4, 1.c4, 1.Nf3 and the London. You let White build a big "
                                     "centre, then hit it with **...e5** (or ...c5).",
             "moves": "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O", "arrows": ["e7e5"]},
            {"type": "walk", "orientation": "black",
             "moves": "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5 O-O Nc6 d5 Ne7 Ne1 Nd7 Nd3 f5 Bd2 Nf6 f3 f4 c5 g5",
             "comments": {"10": "The setup is complete.", "12": "Strike the centre.", "15": "White closes the centre with d5…",
                          "16": "…so the knight heads for the kingside.", "18": "Clear the way for the f-pawn.",
                          "20": "...f5! The storm begins.", "24": "...f4: lock the centre and gain space toward White's king.",
                          "26": "...g5 and next ...g4: this is the famous King's Indian attack. White races on the queenside — "
                                "you must be faster."}},
            {"type": "text", "text": "**Against the London (Bf4)**: same setup, then **...c5 and ...Qb6** — the queen hits b2 and "
                                     "the c-file opens. ...Nh5 can chase the f4-bishop at the right moment.",
             "moves": "d4 Nf6 Bf4 g6 e3 Bg7 Nf3 O-O Be2 d6 h3 c5 c3 Qb6", "arrows": ["b6b2"]},
            {"type": "text", "text": "**Against the fianchetto (g3/Bg2)**: ...Nc6 and ...a6 (the Panno idea), then ...Rb8 and ...b5. "
                                     "**Against f3 (the Sämisch)**: ...e5, and after d5, **...Nh5 and ...f5** at once.",
             "moves": "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 f3 O-O Be3 e5 d5 Nh5 Qd2 f5", "arrows": ["h5f4"]},
            {"type": "play", "side": "black",
             "moves": "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5 O-O Nc6 d5 Ne7 Ne1 Nd7 Nd3 f5 Bd2 Nf6 f3 f4 c5 g5",
             "intro": "Your turn: play Black's moves through the Mar del Plata attack."},
        ],
    },
]
