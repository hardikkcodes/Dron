"""Phase 7d — the attack-first middlegame school: idea lessons (lessons.py format).

Walkthroughs reuse the model games (model_games.py) and your own opening lines, so every position is real.
Checked by `python -m scripts.validate_lessons`.
"""

from __future__ import annotations

MIDDLEGAME_LESSONS: list[dict] = [
    {
        "id": "mg_initiative_ideas", "group": "middlegame", "title": "Development and the initiative",
        "summary": "Why a lead in development beats material — and how to use it before it disappears.",
        "steps": [
            {"type": "text", "text": "**The initiative** means your moves make threats and the opponent must answer them. A "
                                     "**lead in development** is worth more than a pawn — but only for a few moves. Use it: "
                                     "**open lines** (exchange pawns, sacrifice if needed) while the opponent's king is still "
                                     "in the centre."},
            {"type": "walk", "orientation": "white",
             "moves": "e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 Bxb5+ Nbd7 O-O-O",
             "comments": {"6": "Black pins — but gives up the bishop pair next move.",
                          "11": "Every move develops a new piece.", "13": "Qb3: two threats at once.",
                          "19": "Morphy gives a piece to keep the initiative going.",
                          "23": "Castling long: the last piece joins. Black is still undeveloped — the end comes fast."}},
            {"type": "text", "text": "**Rules of thumb:** (1) count developed pieces, not pawns; (2) if you're ahead in "
                                     "development, **open the position**; (3) if behind, **keep it closed** and catch up. "
                                     "In your own games, the Italian, Evans and Smith-Morra are all built on this idea."},
            {"type": "play", "side": "white",
             "moves": "e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 Bxb5+ Nbd7 "
                      "O-O-O Rd8 Rxd7 Rxd7 Rd1 Qe6 Bxd7+ Nxd7 Qb8+ Nxb8 Rd8#",
             "intro": "Play Morphy's moves in the Opera Game."},
        ],
    },
    {
        "id": "mg_kinghunt_ideas", "group": "middlegame", "title": "King hunts: drag the king into the open",
        "summary": "Sacrifice to strip the king's shelter, then chase it with checks into your pieces.",
        "steps": [
            {"type": "text", "text": "**A king hunt** starts with a sacrifice that removes the pawn shield (often on **h7**, "
                                     "**g7** or **f7**). Then every move is a **check**, and each check brings another piece "
                                     "with tempo. Count: if the king can reach safety, the hunt fails."},
            {"type": "walk", "orientation": "white",
             "moves": "d4 e6 Nf3 f5 Nc3 Nf6 Bg5 Be7 Bxf6 Bxf6 e4 fxe4 Nxe4 b6 Ne5 O-O Bd3 Bb7 Qh5 Qe7 Qxh7+ Kxh7 "
                      "Nxf6+ Kh6 Neg4+ Kg5 h4+ Kf4 g3+ Kf3 Be2+ Kg2 Rh2+ Kg1 Kd2#",
             "comments": {"17": "Bd3 and Qh5: the classic battery against h7.", "21": "Qxh7+!! — the pawn shield is gone.",
                          "23": "Double check: the king can't stay.", "25": "Each check drives the king forward…",
                          "29": "…towards White's own back rank.", "35": "Mate — 18 moves after the sacrifice, the king "
                                                                          "died on g1."}},
            {"type": "text", "text": "**When to go for it:** your pieces are close to the king, the defender's pieces are "
                                     "far away, and you have **forcing moves** (checks) after the sacrifice. If you can't see "
                                     "at least three forcing moves, don't sacrifice yet — bring another piece first."},
        ],
    },
    {
        "id": "mg_opposite_ideas", "group": "middlegame", "title": "Opposite-side castling: the race",
        "summary": "When the kings castle on different sides, pawns become battering rams — and speed is everything.",
        "steps": [
            {"type": "text", "text": "With kings on **opposite sides**, you can throw your pawns at the enemy king without "
                                     "weakening your own. It's a **race**: count tempi. Open a file toward the king (pawn "
                                     "storm or a sacrifice), and slow the opponent down with checks and blockades."},
            {"type": "walk", "orientation": "white", "moves": "e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2 O-O O-O-O c6 Bh6",
             "comments": {"10": "Black castles short…", "11": "…White castles long: the race begins.",
                          "13": "Bh6: trade the defender of the dark squares, then h4-h5 to open the h-file."}},
            {"type": "walk", "orientation": "black",
             "moves": "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7 f3 O-O Qd2 Nc6 Bc4 Bd7 O-O-O Rc8 Bb3 Ne5 h4 h5",
             "comments": {"19": "White castles long.", "20": "Black's rook goes to the open c-file — toward White's king.",
                          "22": "...Ne5-c4 hits the queen and the bishop.", "24": "...h5 slows White's storm: in a race, "
                          "stopping the opponent is as good as attacking."}},
            {"type": "text", "text": "**Checklist:** (1) whose attack is faster? (2) can you open a file with a pawn break or a "
                                     "sacrifice (…Rxc3, Bxh6, Nd5)? (3) can one defensive move kill their attack for good? "
                                     "Play these positions in sparring until counting tempi becomes automatic."},
        ],
    },
    {
        "id": "mg_exchange_sac_ideas", "group": "middlegame", "title": "The exchange sacrifice",
        "summary": "Give a rook for a minor piece to open lines, wreck the king's pawns or free your bishops.",
        "steps": [
            {"type": "text", "text": "**The exchange sacrifice** gives a rook (5) for a bishop or knight (3). It pays when it "
                                     "**opens lines to the king**, **destroys the pawn cover** (…Rxc3 smashing c3/b2), or lets "
                                     "your **bishops dominate**. It's the Dragon player's favourite weapon."},
            {"type": "walk", "orientation": "black",
             "moves": "d4 d5 Nf3 e6 e3 c5 c4 Nc6 Nc3 Nf6 dxc5 Bxc5 a3 a6 b4 Bd6 Bb2 O-O Qd2 Qe7 Bd3 dxc4 Bxc4 b5 "
                      "Bd3 Rd8 Qe2 Bb7 O-O Ne5 Nxe5 Bxe5 f4 Bc7 e4 Rac8 e5 Bb6+ Kh1 Ng4 Be4 Qh4 g3 Rxc3 gxh4 Rd2 "
                      "Qxd2 Bxe4+ Qg2 Rh3",
             "comments": {"38": "Both bishops aim at White's king.", "42": "...Qh4!! — the queen is offered.",
                          "44": "...Rxc3! The exchange sacrifice removes the knight that guards e4.",
                          "46": "...Rd2!! deflects the queen from the long diagonal.",
                          "50": "...Rh3 — mate on h2 can't be stopped. Rubinstein, 1907."}},
            {"type": "text", "text": "**When it works:** after the sacrifice you have **open lines and active pieces**, the "
                                     "opponent's king is weakened, and their extra rook has no open file. If none of these "
                                     "holds, keep your rook."},
        ],
    },
    {
        "id": "mg_speculative_ideas", "group": "middlegame", "title": "Sacrifices for the initiative (Tal's way)",
        "summary": "Not every sacrifice must be calculated to the end — but it must create threats the opponent can't parry.",
        "steps": [
            {"type": "text", "text": "**A speculative sacrifice** gives material for **lasting pressure** rather than a forced "
                                     "win. Tal's rule of thumb: after the sacrifice, the opponent must find **several "
                                     "only-moves in a row**, while your attack keeps growing. Check three things: open lines "
                                     "to the king, more attackers than defenders, and no quick consolidation."},
            {"type": "walk", "orientation": "white",
             "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Ba5 d4 exd4 O-O d3 Qb3 Qf6 e5 Qg6 Re1 Nge7 Ba3 b5 Qxb5 Rb8 "
                      "Qa4 Bb6 Nbd2 Bb7 Ne4 Qf5 Bxd3 Qh5 Nf6+ gxf6 exf6 Rg8 Rad1 Qxf3 Rxe7+ Nxe7 Qxd7+ Kxd7 Bf5+ Ke8 Bd7+ Kf8 Bxe7#",
             "comments": {"7": "A pawn for time — the Evans.", "21": "Ba3: Black's king can't castle.",
                          "33": "Nf6+! A whole knight for open lines.", "37": "Rad1 — Anderssen ignores the threat to f3.",
                          "41": "Qxd7+!! — the final sacrifice.", "47": "Mate: the Evergreen Game, 1852."}},
            {"type": "text", "text": "**Before you sacrifice, ask:** what are my threats afterwards? Which defender is missing? "
                                     "Can the opponent give the material back and escape into a calm endgame? If the answers "
                                     "favour you, trust your instinct — that's how attackers improve."},
        ],
    },
    {
        "id": "mg_basics_ideas", "group": "middlegame", "title": "Positional basics every attacker needs",
        "summary": "Outposts, good and bad bishops, and pawn breaks — the minimum to make your attacks work.",
        "steps": [
            {"type": "text", "text": "Attacks need **fuel**. Three positional ideas supply it: **outposts** (squares no enemy "
                                     "pawn can attack — perfect for a knight), **good vs bad bishops** (a bishop blocked by its "
                                     "own pawns is bad), and **pawn breaks** (the pawn move that opens the position on your "
                                     "terms)."},
            {"type": "text", "text": "**Outpost:** in the London, **Ne5** sits on a square Black's pawns can't attack — and "
                                     "supports a kingside attack.",
             "moves": "d4 d5 Bf4 Nf6 e3 e6 Nd2 c5 c3 Nc6 Ngf3 Bd6 Bg3 O-O Bd3 b6 Ne5", "arrows": ["f3e5"]},
            {"type": "text", "text": "**Pawn break:** in the King's Indian, **...f5** is Black's break — it opens the f-file and "
                                     "starts the kingside storm.",
             "moves": "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5 O-O Nc6 d5 Ne7 Ne1 Nd7 Nd3 f5", "arrows": ["f5e4"]},
            {"type": "text", "text": "**Bad bishop:** in the French Advance, Black's light-squared bishop is blocked by the "
                                     "e6/d5 pawns — one reason the Milner-Barry attack works.",
             "moves": "e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Bd7 Be2 Nge7 O-O"},
        ],
    },
    {
        "id": "mg_convert_ideas", "group": "middlegame", "title": "Converting an attack",
        "summary": "When the attack has won material: trade pieces, kill counterplay, and switch to the endgame.",
        "steps": [
            {"type": "text", "text": "Attackers lose many won games by **attacking forever**. Once you're clearly ahead: "
                                     "(1) **trade pieces, not pawns**; (2) remove the opponent's **counter-chances** first "
                                     "(back-rank checks, passed pawns); (3) if the queen trade wins easily, **take it**. "
                                     "The lessons on trades and the endgame units train exactly this."},
            {"type": "text", "text": "**Checklist after you win material:** Is my king safe? Can I force a queen trade? Which "
                                     "of their pieces is still active — trade that one. Then push your extra pawn."},
        ],
    },
    {
        "id": "mg_prophylaxis_ideas", "group": "middlegame", "title": "Prophylaxis against counter-attacks",
        "summary": "Ask what your opponent wants — and stop it before you attack.",
        "steps": [
            {"type": "text", "text": "**Prophylaxis** = before your move, ask **\"what does my opponent want to do?\"** If their "
                                     "plan is dangerous, spend one move stopping it — then attack. Classic examples: **h3/…h6** "
                                     "against back-rank and pin ideas, **Kb1** after castling long, **a3** against …Nb4."},
            {"type": "text", "text": "In the Dragon, **...h5** stops White's h-pawn storm — a prophylactic move in the middle of "
                                     "a race.",
             "moves": "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7 f3 O-O Qd2 Nc6 Bc4 Bd7 O-O-O Rc8 Bb3 Ne5 h4 h5"},
        ],
    },
]
