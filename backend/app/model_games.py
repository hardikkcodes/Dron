"""Model games for "guess the move" — classic attacking games (moves are public facts; notes are Dron's own).

`side` = the attacker whose moves you guess; guessing starts after `from_ply`. Notes are keyed by ply (1-based)
and describe only what happens on the board. `spar` = how many plies to play before a sparring game from the
game's critical position. `python -m scripts.validate_model_games` replays every game and checks the finish.
"""

from __future__ import annotations

MODEL_GAMES: list[dict] = [
    {
        "id": "opera", "title": "The Opera Game", "white": "Paul Morphy", "black": "Duke of Brunswick & Count Isouard",
        "year": 1858, "event": "Paris", "opening": "Philidor Defence", "side": "white", "from_ply": 6, "finish": "mate",
        "themes": ["development", "initiative", "uncastled king", "queen sacrifice"], "spar": 19,
        "moves": "e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 Bxb5+ Nbd7 "
                 "O-O-O Rd8 Rxd7 Rxd7 Rd1 Qe6 Bxd7+ Nxd7 Qb8+ Nxb8 Rd8#",
        "summary": "Every White move develops with a threat while Black's king never leaves the centre.",
        "notes": {"7": "Opening the centre against an undeveloped opponent.", "11": "Bc4 — aiming at f7.",
                  "13": "Qb3: double attack on f7 and b7.", "17": "Bg5 develops with a pin.",
                  "19": "Nxb5! A piece for open lines.", "21": "Check — and the pin on d7 begins.",
                  "23": "Castling long brings the rook to the d-file at once.", "25": "Rxd7! Eliminating a defender.",
                  "31": "Qb8+!! The queen sacrifice.", "33": "Checkmate with the last two pieces."},
    },
    {
        "id": "evergreen", "title": "The Evergreen Game", "white": "Adolf Anderssen", "black": "Jean Dufresne",
        "year": 1852, "event": "Berlin", "opening": "Evans Gambit", "side": "white", "from_ply": 8, "finish": "mate",
        "themes": ["gambit", "initiative", "king hunt", "queen sacrifice"], "spar": 32,
        "moves": "e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Ba5 d4 exd4 O-O d3 Qb3 Qf6 e5 Qg6 Re1 Nge7 Ba3 b5 Qxb5 Rb8 "
                 "Qa4 Bb6 Nbd2 Bb7 Ne4 Qf5 Bxd3 Qh5 Nf6+ gxf6 exf6 Rg8 Rad1 Qxf3 Rxe7+ Nxe7 Qxd7+ Kxd7 Bf5+ Ke8 Bd7+ Kf8 Bxe7#",
        "summary": "The Evans Gambit at its finest: a pawn, then pieces, for a lead in development and open lines.",
        "notes": {"7": "The Evans Gambit.", "13": "White castles and leaves the d-pawn — development first.",
                  "17": "e5 gains space with tempo.", "21": "Ba3 stops Black from castling.",
                  "33": "Nf6+! A knight sacrifice to open the e-file and the long diagonal.",
                  "39": "Rxe7+! Another sacrifice.", "41": "Qxd7+!! The queen too.",
                  "47": "Checkmate with two bishops."},
    },
    {
        "id": "immortal", "title": "The Immortal Game", "white": "Adolf Anderssen", "black": "Lionel Kieseritzky",
        "year": 1851, "event": "London", "opening": "King's Gambit", "side": "white", "from_ply": 4, "finish": "mate",
        "themes": ["gambit", "sacrifices", "development"], "spar": 30,
        "moves": "e4 e5 f4 exf4 Bc4 Qh4+ Kf1 b5 Bxb5 Nf6 Nf3 Qh6 d3 Nh5 Nh4 Qg5 Nf5 c6 g4 Nf6 Rg1 cxb5 h4 Qg6 "
                 "h5 Qg5 Qf3 Ng8 Bxf4 Qf6 Nc3 Bc5 Nd5 Qxb2 Bd6 Bxg1 e5 Qxa1+ Ke2 Na6 Nxg7+ Kd8 Qf6+ Nxf6 Be7#",
        "summary": "White gives a bishop, both rooks and the queen — and mates with three minor pieces.",
        "notes": {"3": "The King's Gambit.", "19": "g4: the pawns join the attack.",
                  "21": "Rg1 — White ignores the bishop on b5.", "33": "Nd5 and every piece points at the king.",
                  "35": "Bd6!! giving both rooks.", "41": "Nxg7+ — the king is driven out.",
                  "43": "Qf6+!! The final sacrifice.", "45": "Checkmate by the minor pieces."},
    },
    {
        "id": "lasker_thomas", "title": "The king walk to g1", "white": "Edward Lasker", "black": "George Alan Thomas",
        "year": 1912, "event": "London", "opening": "Dutch Defence", "side": "white", "from_ply": 14, "finish": "mate",
        "themes": ["queen sacrifice", "king hunt", "Greek-gift pattern"], "spar": 20,
        "moves": "d4 e6 Nf3 f5 Nc3 Nf6 Bg5 Be7 Bxf6 Bxf6 e4 fxe4 Nxe4 b6 Ne5 O-O Bd3 Bb7 Qh5 Qe7 Qxh7+ Kxh7 "
                 "Nxf6+ Kh6 Neg4+ Kg5 h4+ Kf4 g3+ Kf3 Be2+ Kg2 Rh2+ Kg1 Kd2#",
        "summary": "A queen sacrifice on h7 drags Black's king all the way across the board.",
        "notes": {"15": "Ne5 eyes the kingside.", "17": "Bd3: queen and bishop aim at h7.",
                  "19": "Qh5 threatens Qxh7#.", "21": "Qxh7+!! The queen sacrifice.",
                  "23": "Double check — the king must move forward.", "27": "Every check pulls the king further.",
                  "35": "Kd2#: the king steps aside and the rook on a1 gives mate."},
    },
    {
        "id": "reti_tartakower", "title": "Réti's queen sacrifice", "white": "Richard Réti", "black": "Savielly Tartakower",
        "year": 1910, "event": "Vienna", "opening": "Caro-Kann", "side": "white", "from_ply": 8, "finish": "mate",
        "themes": ["uncastled king", "queen sacrifice", "development"], "spar": 14,
        "moves": "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6 Qd3 e5 dxe5 Qa5+ Bd2 Qxe5 O-O-O Nxe4 Qd8+ Kxd8 Bg5+ Kc7 Bd8#",
        "summary": "Black grabs material with the king in the centre — and is mated in eleven moves.",
        "notes": {"9": "Qd3 sets a trap.", "10": "...e5 — natural, and a mistake.", "15": "Castling long: the rook hits d8.",
                  "16": "Black takes the knight…", "17": "Qd8+!! The queen sacrifice.", "21": "Checkmate."},
    },
    {
        "id": "rotlewi_rubinstein", "title": "Rubinstein's Immortal", "white": "Georg Rotlewi", "black": "Akiba Rubinstein",
        "year": 1907, "event": "Łódź", "opening": "Queen's Gambit (Tarrasch setup)", "side": "black", "from_ply": 30,
        "finish": "resign", "themes": ["exchange sacrifice", "two bishops", "attack on the long diagonal"], "spar": 42,
        "moves": "d4 d5 Nf3 e6 e3 c5 c4 Nc6 Nc3 Nf6 dxc5 Bxc5 a3 a6 b4 Bd6 Bb2 O-O Qd2 Qe7 Bd3 dxc4 Bxc4 b5 "
                 "Bd3 Rd8 Qe2 Bb7 O-O Ne5 Nxe5 Bxe5 f4 Bc7 e4 Rac8 e5 Bb6+ Kh1 Ng4 Be4 Qh4 g3 Rxc3 gxh4 Rd2 "
                 "Qxd2 Bxe4+ Qg2 Rh3",
        "summary": "Rubinstein's two bishops on the long diagonals — and a queen offer that decides the game.",
        "notes": {"38": "...Bb6+ — the bishop joins the attack from the other diagonal.", "40": "...Ng4! threatening ...Qh4.",
                  "42": "...Qh4!! offering the queen.", "44": "...Rxc3! The exchange sacrifice clears the long diagonal.",
                  "46": "...Rd2!! another rook offer.", "48": "...Bxe4+ — both bishops rake the king.",
                  "50": "...Rh3: unstoppable mate with ...Rxh2."},
    },
    {
        "id": "levitsky_marshall", "title": "The gold coins game", "white": "Stepan Levitsky", "black": "Frank Marshall",
        "year": 1912, "event": "Breslau", "opening": "French Defence (Tarrasch)", "side": "black", "from_ply": 30,
        "finish": "resign", "themes": ["speculative sacrifice", "queen offer", "attack on the castled king"], "spar": 40,
        "moves": "d4 e6 e4 d5 Nc3 c5 Nf3 Nc6 exd5 exd5 Be2 Nf6 O-O Be7 Bg5 O-O dxc5 Be6 Nd4 Bxc5 Nxe6 fxe6 "
                 "Bg4 Qd6 Bh3 Rae8 Qd2 Bb4 Bxf6 Rxf6 Rad1 Qc5 Qe2 Bxc3 bxc3 Qxc3 Rxd5 Nd4 Qh5 Ref8 Re5 Rh6 "
                 "Qg5 Rxh3 Rc5 Qg3",
        "summary": "Marshall's ...Qg3!! — the queen offer so beautiful that spectators showered the board with gold coins.",
        "notes": {"40": "...Ref8: every Black piece is aimed at f2 and h2.", "42": "...Rh6 swings the rook to the kingside.",
                  "44": "...Rxh3! removing a defender.", "46": "...Qg3!! The queen can be taken three ways — each loses."},
    },
]

MODEL_BY_ID = {g["id"]: g for g in MODEL_GAMES}
