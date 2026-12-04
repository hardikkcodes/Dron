"""The course: 8 levels (rating bands) x 6 tracks of units. Pure data — see docs/CURRICULUM.md.

A unit is the old "syllabus module" plus a level and a track; ids of the original 31 modules are kept so
existing progress carries over. Unit kinds (how it's trained and when it's mastered — see syllabus.py):

  safety                 "what's loose?" spotting (generated positions) — the board-safety habit
  tactics(themes)        themed puzzles; mastered when every theme's rating reaches the level target
  endgame(lessons)       tablebase-checked endgame lessons
  lesson(lesson_ids)     interactive lessons (openings, traps, trades, plans, defence)
  mg_ideas               a middlegame idea: lessons, guess-the-move through a model game, one sparring game
  opening_course         an opening as a mini-course: lessons, your lines (seeded into the repertoire), line
                         trainer, "what's the move?" mix, test, sparring from key positions (Phase 7c);
                         soon=True = listed, content in a later update
  games(count)           mistakes from your own games fixed in review (cumulative)
  convert(count)         winning endgames from your games converted against perfect defence
  play(count)            finished games against Dron (cumulative)

The same theme may come back at a higher level with a higher rating target — that's the spiral.
"""

from __future__ import annotations

# Rank names/colours are mirrored in frontend/src/rank.ts — keep them in sync.
LEVELS: list[dict] = [
    {"id": "l1", "title": "Newbie", "lo": 0, "hi": 1000, "color": "#808080",
     "blurb": "Board safety: never hang a piece, take what's free, and know the basic mates."},
    {"id": "l2", "title": "Pupil", "lo": 1000, "hi": 1200, "color": "#008000",
     "blurb": "Double attacks, your first repertoire, king & pawn basics, real games with review."},
    {"id": "l3", "title": "Specialist", "lo": 1200, "hi": 1400, "color": "#03a89e",
     "blurb": "Line tactics, three-move combinations, simple plans, opposition and defending."},
    {"id": "l4", "title": "Expert", "lo": 1400, "hi": 1600, "color": "#0000ff",
     "blurb": "Combinations and mating patterns, Lucena & Philidor, trades and converting."},
    {"id": "l5", "title": "Candidate Master", "lo": 1600, "hi": 1800, "color": "#aa00aa",
     "blurb": "Quiet moves, line geometry, a full repertoire and endgame technique."},
    {"id": "l6", "title": "Master", "lo": 1800, "hi": 2000, "color": "#ff8c00",
     "blurb": "Sacrifices and attacks, long calculation, minor-piece and queen endgames."},
    {"id": "l7", "title": "International Master", "lo": 2000, "hi": 2200, "color": "#ff5500",
     "blurb": "Master-level tactics and endgames, and learning from a large body of your own games."},
    {"id": "l8", "title": "Grandmaster", "lo": 2200, "hi": 2400, "color": "#ff0000",
     "blurb": "Maintenance and specialisation: your openings, your weak spots, tournament play."},
]
LEVEL_INDEX = {lv["id"]: i for i, lv in enumerate(LEVELS)}

TRACKS: dict[str, dict] = {
    "tactics": {"title": "Tactics", "area": "tactics"},
    "calculation": {"title": "Calculation", "area": "tactics"},
    "openings": {"title": "Openings", "area": "openings"},
    "strategy": {"title": "Strategy", "area": "middlegame"},
    "endgames": {"title": "Endgames", "area": "endgames"},
    "competition": {"title": "Competition", "area": "play"},
}


def _u(uid: str, level: int, track: str, kind: str, title: str, desc: str, **work) -> dict:
    return {"id": uid, "level": level - 1, "track": track, "kind": kind, "title": title, "desc": desc,
            "area": TRACKS[track]["area"], **work}


UNITS: list[dict] = [
    # ------------------------------------------------------------------ Level 1 · Newbie
    _u("l1_safety", 1, "tactics", "safety", "Safety check", "Before every move: what's attacked, what's defended — yours and theirs.",
       themes=["hangingPiece"]),
    _u("f_hanging", 1, "tactics", "tactics", "Free pieces", "Take what's free — and never leave your own pieces hanging.",
       themes=["hangingPiece"]),
    _u("f_fork", 1, "tactics", "tactics", "Forks", "One piece attacking two: the most common tactic in real games.",
       themes=["fork"]),
    _u("f_mate1", 1, "calculation", "tactics", "Mate in one", "See every checkmate that's on the board — checks first.",
       themes=["mateIn1"]),
    _u("f_principles", 1, "openings", "lesson", "Opening principles", "Center, development, castling — and the classic beginner mistakes.",
       lesson_ids=["op_principles"]),
    _u("f_traps", 1, "openings", "lesson", "Classic traps", "Fall for none of them, use all of them.",
       lesson_ids=["trap_scholars", "trap_legal", "trap_blackburne"]),
    _u("f_basic_mates", 1, "endgames", "endgame", "Basic checkmates", "Mate with a queen or a rook — without stalemating.",
       lessons=["kq_k", "kr_k"]),
    _u("f_games", 1, "competition", "games", "Learn from your games", "Fix 10 mistakes from your own games — the fastest way to stop repeating them.",
       count=10),

    # ------------------------------------------------------------------ Level 2 · Pupil
    _u("l2_defender", 2, "tactics", "tactics", "Remove the defender", "Capture or chase away the piece that holds everything together.",
       themes=["capturingDefender"]),
    _u("l2_promotion", 2, "tactics", "tactics", "Passed pawns & promotion", "Push, promote, and stop the opponent's runners.",
       themes=["advancedPawn", "promotion"]),
    _u("l2_double", 2, "tactics", "tactics", "Double attacks & queen forks", "One move, two threats — the queen and knight are the best at it.",
       themes=["fork"]),
    _u("l2_pins", 2, "tactics", "tactics", "Pins: the basics", "A piece that can't move is a piece you can attack.",
       themes=["pin"]),
    _u("f_backrank", 2, "calculation", "tactics", "Back-rank & mate in two", "Forcing lines: the back-rank mate and two-move mating combinations.",
       themes=["backRankMate", "mateIn2"]),
    _u("op_italian", 2, "openings", "opening_course", "Italian Game (attacking)", "Aim at f7, c3 + d4, the Møller Attack and the Fried Liver.",
       color="white", lessons=['op_italian_ideas', 'op_fried_liver', 'trap_legal'], lines={'Møller Attack': 'e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 cxd4 Bb4+ Nc3 Nxe4 O-O Bxc3 d5', 'Against 4...d6': 'e4 e5 Nf3 Nc6 Bc4 Bc5 c3 d6 d4 exd4 cxd4 Bb6 Nc3 Nf6 O-O O-O', 'Two Knights: Fried Liver': 'e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5 Nxf7 Kxf7 Qf3+ Ke6 Nc3', 'Two Knights: 5...Na5': 'e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 Bb5+ c6 dxc6 bxc6 Be2 h6 Nf3 e4 Ne5', 'Traxler: 5.Bxf7+': 'e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 Bc5 Bxf7+ Ke7 Bb3'}, spar=['e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 cxd4 Bb4+ Nc3 Nxe4 O-O Bxc3 d5', 'e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 Bb5+ c6 dxc6 bxc6 Be2']),
    _u("op_caro", 2, "openings", "opening_course", "Caro-Kann Defence", "A solid centre, the bishop out before ...e6, and ...c5 counter-attacks.",
       color="black", lessons=['op_caro_ideas', 'trap_caro_smothered'], lines={'Classical': 'e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5 Ng3 Bg6 h4 h6 Nf3 Nd7 h5 Bh7 Bd3 Bxd3 Qxd3 e6 Bd2 Ngf6 O-O-O Be7', 'Advance': 'e4 c6 d4 d5 e5 Bf5 Nf3 e6 Be2 c5 O-O Nc6', 'Exchange': 'e4 c6 d4 d5 exd5 cxd5 Bd3 Nc6 c3 Qc7 Ne2 Bg4', 'Panov': 'e4 c6 d4 d5 exd5 cxd5 c4 Nf6 Nc3 e6 Nf3 Bb4', 'Fantasy': 'e4 c6 d4 d5 f3 e6 Nc3 Bb4', 'Two Knights': 'e4 c6 Nc3 d5 Nf3 Bg4 h3 Bxf3 Qxf3 e6'}, spar=['e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5 Ng3 Bg6', 'e4 c6 d4 d5 e5 Bf5 Nf3 e6 Be2 c5']),
    _u("op_kid", 2, "openings", "opening_course", "King's Indian setup", "One simple setup against 1.d4, 1.c4, 1.Nf3 and the London — then the kingside storm.",
       color="black", lessons=['op_kid_ideas'], lines={'Classical: Mar del Plata': 'd4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5 O-O Nc6 d5 Ne7 Ne1 Nd7 Nd3 f5 Bd2 Nf6 f3 f4 c5 g5', 'Against the London': 'd4 Nf6 Bf4 g6 e3 Bg7 Nf3 O-O Be2 d6 h3 c5 c3 Qb6', 'Against the fianchetto': 'd4 Nf6 Nf3 g6 g3 Bg7 Bg2 O-O O-O d6 c4 Nc6 Nc3 a6', 'Against the Sämisch': 'd4 Nf6 c4 g6 Nc3 Bg7 e4 d6 f3 O-O Be3 e5 d5 Nh5 Qd2 f5'}, spar=['d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5 O-O Nc6 d5 Ne7', 'd4 Nf6 Bf4 g6 e3 Bg7 Nf3 O-O Be2 d6']),
    _u("f_kp", 2, "endgames", "endgame", "King & pawn basics", "When a lone pawn wins, and how to stop it when it doesn't.",
       lessons=["kp_front", "kp_defend"]),
    _u("l2_pawn_endings", 2, "endgames", "tactics", "Pawn endgames", "Count tempi, race pawns and use the king actively.",
       themes=["pawnEndgame"]),
    _u("c_play", 2, "competition", "play", "Play & review", "Play 5 games against Dron and fix your mistakes after each one.",
       count=5),

    _u("mg_initiative", 2, "strategy", "mg_ideas", "Development and the initiative", "Why a lead in development beats material — and how to cash it in.",
       lessons=['mg_initiative_ideas'], model_games=['opera', 'reti_tartakower']),
    _u("mg_f7", 2, "strategy", "tactics", "Attacking f7 and the uncastled king", "The weakest square in the opening — and how to hit it.",
       themes=['attackingF2F7'], model_games=['immortal']),

    # ------------------------------------------------------------------ Level 3 · Specialist
    _u("c_pins", 3, "tactics", "tactics", "Pins & skewers", "Line tactics: pin the piece, then win it.",
       themes=["pin", "skewer"]),
    _u("c_discovered", 3, "tactics", "tactics", "Discovered attacks", "Move one piece to unleash another.",
       themes=["discoveredAttack", "doubleCheck"]),
    _u("l3_trapped", 3, "tactics", "tactics", "Trapped pieces", "Hunt pieces with no squares left — and keep yours free.",
       themes=["trappedPiece"]),
    _u("l3_long", 3, "calculation", "tactics", "Three-move combinations", "Calculate a forcing line to the end before you start it.",
       themes=["long"]),
    _u("op_vs_philidor", 3, "openings", "opening_course", "Beating the Philidor", "3.d4 and sacrifices on f7 — you scored 11% here as White.",
       color="white", lessons=['op_philidor_ideas', 'trap_philidor_qd5', 'trap_legal'], lines={'3...exd4': 'e4 e5 Nf3 d6 d4 exd4 Nxd4 Nf6 Nc3 Be7 Bc4 O-O O-O', 'Lion: 3...Nf6': 'e4 e5 Nf3 d6 d4 Nf6 Nc3 Nbd7 Bc4 Be7 O-O O-O Re1 c6 a4', 'Trap: 3...Nd7 4...Be7?': 'e4 e5 Nf3 d6 d4 Nd7 Bc4 Be7 dxe5 dxe5 Qd5 Nh6 Bxh6', '3...Bg4': 'e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3'}, spar=['e4 e5 Nf3 d6 d4 exd4 Nxd4 Nf6 Nc3 Be7 Bc4 O-O O-O', 'e4 e5 Nf3 d6 d4 Nf6 Nc3 Nbd7 Bc4 Be7']),
    _u("op_smith_morra", 3, "openings", "opening_course", "Smith-Morra Gambit", "Against the Sicilian: a pawn for development and open lines.",
       color="white", lessons=['op_smith_morra_ideas', 'trap_siberian'], lines={'Accepted: main setup': 'e4 c5 d4 cxd4 c3 dxc3 Nxc3 Nc6 Nf3 d6 Bc4 e6 O-O Nf6 Qe2 Be7 Rd1 e5 h3', 'Declined: 3...Nf6': 'e4 c5 d4 cxd4 c3 Nf6 e5 Nd5 cxd4 d6 Nf3 Nc6 Bc4 Nb6 Bb5', '3...d3': 'e4 c5 d4 cxd4 c3 d3 Bxd3 Nc6 Nf3'}, spar=['e4 c5 d4 cxd4 c3 dxc3 Nxc3 Nc6 Nf3 d6 Bc4 e6 O-O Nf6', 'e4 c5 d4 cxd4 c3 Nf6 e5 Nd5 cxd4']),
    _u("op_london", 3, "openings", "opening_course", "London System + Jobava", "Your 1.d4 system — with h4-h5 storms and the sharp Jobava version.",
       color="white", weapon=True, clash='1.d4 instead of your 1.e4', lessons=['op_london_ideas', 'trap_englund'], lines={'London: main setup': 'd4 d5 Bf4 Nf6 e3 e6 Nd2 c5 c3 Nc6 Ngf3 Bd6 Bg3 O-O Bd3 b6 Ne5', "London vs King's Indian": 'd4 Nf6 Bf4 g6 Nf3 Bg7 e3 O-O Be2 d6 h3 c5 c3', 'The Nb5 trick': 'd4 d5 Bf4 c5 e3 Qb6 Nc3 Qxb2 Nb5', 'Jobava London': 'd4 d5 Nc3 Nf6 Bf4 e6 e3 Bb4 Nge2'}, spar=['d4 d5 Bf4 Nf6 e3 e6 Nd2 c5 c3 Nc6 Ngf3 Bd6 Bg3 O-O Bd3', 'd4 d5 Nc3 Nf6 Bf4 e6 e3']),
    _u("op_evans", 3, "openings", "opening_course", "Evans Gambit", "A pawn for a huge centre against 3...Bc5.",
       color="white", weapon=True, clash='4.b4 instead of your Italian 4.c3', lessons=['op_evans_ideas'], lines={'Accepted: 5...Ba5': 'e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Ba5 d4 exd4 O-O', 'Accepted: 5...Be7': 'e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Be7 d4 Na5 Be2', 'Declined: 4...Bb6': 'e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bb6 a4 a6 Nc3'}, spar=['e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Ba5 d4 exd4 O-O']),
    _u("op_fantasy", 3, "openings", "opening_course", "Against the Caro-Kann: Fantasy", "3.f3 keeps the full centre and opens the f-file.",
       color="white", lessons=['op_fantasy_ideas'], lines={'3...dxe4': 'e4 c6 d4 d5 f3 dxe4 fxe4 e5 Nf3 exd4 Bc4', '3...e6': 'e4 c6 d4 d5 f3 e6 Nc3 Bb4 Bf4 Ne7 Qd3', '3...g6': 'e4 c6 d4 d5 f3 g6 Nc3 Bg7 Be3 Qb6 Qd2'}, spar=['e4 c6 d4 d5 f3 dxe4 fxe4 e5 Nf3']),
    _u("op_french_adv", 3, "openings", "opening_course", "French: Advance + Milner-Barry", "Against 1...e6: space, then a gambit and the Greek gift.",
       color="white", lessons=['op_french_adv_ideas'], lines={'Milner-Barry Gambit': 'e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Qb6 Bd3 cxd4 cxd4 Bd7 O-O Nxd4 Nxd4 Qxd4 Nc3', 'Against ...Bd7': 'e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Bd7 Be2 Nge7 O-O', 'Against 4...Qb6': 'e4 e6 d4 d5 e5 c5 c3 Qb6 Nf3 Bd7 Be2 Bb5 O-O'}, spar=['e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Qb6 Bd3 cxd4 cxd4 Bd7 O-O Nxd4 Nxd4 Qxd4 Nc3', 'e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Bd7 Be2']),
    _u("c_traps", 3, "openings", "lesson", "Traps in popular openings", "The traps that decide real games in the QGD, Ruy Lopez, Sicilian and against 1.d4.",
       lesson_ids=["trap_elephant", "trap_englund", "trap_siberian", "trap_noahs_ark", "trap_mortimer"]),
    _u("c_plan", 3, "strategy", "lesson", "Plans after the opening", "A simple checklist for finding a plan when nothing is happening.",
       lesson_ids=["mg_plan"]),
    _u("c_opposition", 3, "endgames", "endgame", "Opposition & fortresses", "Win the opposition, and know the drawing corners.",
       lessons=["kp_opposition", "kp_rook_pawn"]),
    _u("l3_rook_endings", 3, "endgames", "tactics", "Rook endgames in practice", "The most common endgame: activity, checks from behind, cutting the king.",
       themes=["rookEndgame"]),
    _u("c_defense", 3, "competition", "lesson", "Saving bad positions", "Defend under attack and turn lost games into draws.",
       lesson_ids=["def_defending", "def_save"]),

    _u("mg_greek_gift", 3, "strategy", "tactics", "Greek gift & kingside sacrifices", "Bxh7+, Ng5, Qh5 — the most famous attacking pattern.",
       themes=['kingsideAttack'], model_games=['lasker_thomas']),
    _u("mg_kinghunt", 3, "strategy", "mg_ideas", "King hunts", "Strip the king's shelter, then chase it with checks into your pieces.",
       lessons=['mg_kinghunt_ideas'], model_games=['lasker_thomas', 'immortal']),

    # ------------------------------------------------------------------ Level 4 · Expert
    _u("c_deflection", 4, "tactics", "tactics", "Deflection & attraction", "Drag defenders away, or lure pieces onto bad squares.",
       themes=["deflection", "attraction"]),
    _u("l4_patterns", 4, "tactics", "tactics", "Mating patterns I", "Smothered, Arabian, Anastasia's and Boden's mates.",
       themes=["smotheredMate", "arabianMate", "anastasiaMate", "bodenMate"]),
    _u("c_mates", 4, "calculation", "tactics", "Mating attacks", "Calculate forcing lines to the king.",
       themes=["mateIn2", "mateIn3", "kingsideAttack"]),
    _u("op_vienna", 4, "openings", "opening_course", "Vienna Gambit", "Your second weapon against 1...e5: f4 and the open f-file.",
       color="white", weapon=True, clash='2.Nc3 instead of your 2.Nf3', lessons=['op_vienna_ideas'], lines={'Gambit: 3...d5': 'e4 e5 Nc3 Nf6 f4 d5 fxe5 Nxe4 Nf3 Be7 d4 O-O Bd3 f5', 'Gambit: 3...exf4': 'e4 e5 Nc3 Nf6 f4 exf4 e5 Ng8 Nf3 d6 d4', 'Gambit: 3...d6': 'e4 e5 Nc3 Nf6 f4 d6 Nf3 Nc6 Bb5', 'Against 2...Nc6': 'e4 e5 Nc3 Nc6 Bc4 Nf6 d3 Bc5 f4 d6 Nf3'}, spar=['e4 e5 Nc3 Nf6 f4 d5 fxe5 Nxe4 Nf3 Be7 d4 O-O']),
    _u("op_pirc150", 4, "openings", "opening_course", "150 Attack", "Against the Pirc and Modern: Be3, Qd2 and an h-pawn storm.",
       color="white", lessons=['op_pirc150_ideas'], lines={'Pirc: Black castles': 'e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2 O-O O-O-O c6 Bh6', 'Pirc: 5...c6 6...b5': 'e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2 c6 f3 b5 h4 h5 Nh3', 'Modern': 'e4 g6 d4 Bg7 Nc3 d6 Be3 a6 Qd2 Nd7 f3 b5 h4'}, spar=['e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2 O-O O-O-O', 'e4 g6 d4 Bg7 Nc3 d6 Be3 a6 Qd2']),
    _u("op_scandi", 4, "openings", "opening_course", "Against the Scandinavian", "3.Nc3, Bc4 and a fast attack on the queen.",
       color="white", lessons=['op_scandi_ideas'], lines={'3...Qa5': 'e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6 Nf3 c6 Bc4 Bf5 Bd2 e6 Qe2', '3...Qd6': 'e4 d5 exd5 Qxd5 Nc3 Qd6 d4 Nf6 Nf3 a6 Be3', '3...Qd8': 'e4 d5 exd5 Qxd5 Nc3 Qd8 d4 Nf6 Nf3 Bg4 h3', '2...Nf6': 'e4 d5 exd5 Nf6 d4 Nxd5 Nf3 g6 c4 Nb6 Nc3'}, spar=['e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6 Nf3 c6 Bc4', 'e4 d5 exd5 Nf6 d4 Nxd5 Nf3']),
    _u("op_dragon", 4, "openings", "opening_course", "Sicilian Dragon", "Your second weapon against 1.e4: opposite-side attacks and ...Rxc3.",
       color="black", weapon=True, clash='1...c5 instead of your Caro-Kann 1...c6', lessons=['op_dragon_ideas'], lines={'Yugoslav Attack': 'e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7 f3 O-O Qd2 Nc6 Bc4 Bd7 O-O-O Rc8 Bb3 Ne5 h4 h5', 'Classical 6.Be2': 'e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be2 Bg7 O-O O-O Be3 Nc6 Nb3 Be6', 'Against the Alapin': 'e4 c5 c3 Nf6 e5 Nd5 d4 cxd4 Nf3 Nc6', 'Against 3.Bb5+': 'e4 c5 Nf3 d6 Bb5+ Bd7 Bxd7+ Qxd7 O-O Nc6'}, spar=['e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7 f3 O-O Qd2 Nc6 Bc4 Bd7 O-O-O Rc8']),
    _u("c_trades", 4, "strategy", "lesson", "Trading: queens & pieces", "When to trade queens, pieces and rooks — judged on positions from your own games.",
       lesson_ids=["mg_queen_trade", "mg_piece_trades", "mg_rook_trades"]),
    _u("c_rooks", 4, "endgames", "endgame", "Lucena & Philidor", "The two rook-endgame positions every club player must know.",
       lessons=["lucena", "philidor"]),
    _u("c_convert", 4, "endgames", "convert", "Convert winning endgames", "Win the endgames you were winning in your own games — against perfect defence.",
       count=3),
    _u("l4_games", 4, "competition", "games", "Mistake hunt", "Fix 25 mistakes from your games — patterns you repeat are patterns you can fix.",
       count=25),

    _u("mg_opposite", 4, "strategy", "mg_ideas", "Opposite-side castling races", "Pawn storms, open files and counting tempi.",
       lessons=['mg_opposite_ideas'], spar=['e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2 O-O O-O-O c6'], spar_side='white'),
    _u("mg_exchange_sac", 4, "strategy", "mg_ideas", "The exchange sacrifice", "A rook for a minor piece to open lines and free your bishops.",
       lessons=['mg_exchange_sac_ideas'], model_games=['rotlewi_rubinstein']),
    _u("mg_exposed", 4, "strategy", "tactics", "Hunting the exposed king", "Finish the job when the king has no shelter.",
       themes=['exposedKing'], model_games=['evergreen']),

    # ------------------------------------------------------------------ Level 5 · Candidate Master
    _u("a_lines", 5, "tactics", "tactics", "Clearance & interference", "Open lines and cut them — advanced geometry.",
       themes=["clearance", "interference", "xRayAttack"]),
    _u("l5_patterns", 5, "tactics", "tactics", "Mating patterns II", "Hook, dovetail and double-bishop mates.",
       themes=["hookMate", "dovetailMate", "doubleBishopMate"]),
    _u("a_quiet", 5, "calculation", "tactics", "Quiet moves & in-between moves", "The non-checking, non-capturing moves strong players find.",
       themes=["quietMove", "intermezzo", "defensiveMove"]),
    _u("op_bronstein", 5, "openings", "opening_course", "Caro-Kann: Bronstein-Larsen", "4...Nf6 5.Nxf6+ gxf6 — the attacking Caro-Kann.",
       color="black", weapon=True, clash='4...Nf6 instead of your Classical 4...Bf5', lessons=['op_bronstein_ideas'], lines={'Main: 6.Nf3': 'e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6 Nxf6+ gxf6 Nf3 Bg4 Be2 e6 O-O Bd6', '6.c3': 'e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6 Nxf6+ gxf6 c3 Bf5 Nf3 e6 g3 Qc7'}, spar=['e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6 Nxf6+ gxf6 Nf3 Bg4']),
    _u("a_technique", 5, "endgames", "endgame", "Endgame technique", "Rook vs pawn, queen vs pawn, and the wrong bishop.",
       lessons=["rook_vs_pawn", "q_vs_p", "wrong_bishop"]),
    _u("a_zugzwang", 5, "endgames", "tactics", "Zugzwang", "Win by making every move bad for the opponent.",
       themes=["zugzwang"]),
    _u("l5_play", 5, "competition", "play", "Tournament practice", "15 games against Dron in total, each one reviewed.",
       count=15),

    _u("mg_speculative", 5, "strategy", "mg_ideas", "Sacrifices for the initiative", "Tal's way: sacrifices that create more threats than the opponent can meet.",
       lessons=['mg_speculative_ideas'], model_games=['evergreen', 'levitsky_marshall']),
    _u("mg_basics", 5, "strategy", "mg_ideas", "Positional basics for attackers", "Outposts, good and bad bishops, pawn breaks — the fuel for attacks.",
       lessons=['mg_basics_ideas'], spar=['d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5 O-O Nc6 d5 Ne7 Ne1 Nd7 Nd3 f5'], spar_side='black'),

    # ------------------------------------------------------------------ Level 6 · Master
    _u("a_sacrifice", 6, "tactics", "tactics", "Sacrifices", "Give material to break the king's shelter.",
       themes=["sacrifice", "exposedKing"]),
    _u("l6_wings", 6, "tactics", "tactics", "Attacks on both wings", "Queenside attacks and double attacks across the board.",
       themes=["queensideAttack"]),
    _u("l6_long", 6, "calculation", "tactics", "Long combinations", "Four moves and more: calculate to the very end.",
       themes=["veryLong", "mateIn4"]),
    _u("a_minor_mates", 6, "endgames", "endgame", "Minor-piece mates", "Two bishops, then the famous bishop-and-knight mate.",
       lessons=["kbb_k", "kbn_k"]),
    _u("l6_minor_endings", 6, "endgames", "tactics", "Minor-piece endgames", "Good and bad bishops, knight vs bishop.",
       themes=["bishopEndgame", "knightEndgame"]),
    _u("l6_queen_endings", 6, "endgames", "tactics", "Queen endgames", "Checks, shelter and the passed pawn.",
       themes=["queenEndgame", "queenRookEndgame"]),

    _u("mg_convert", 6, "strategy", "mg_ideas", "Converting an attack", "Trade pieces, kill counterplay, switch to the endgame.",
       lessons=['mg_convert_ideas']),
    _u("mg_prophylaxis", 6, "strategy", "mg_ideas", "Prophylaxis against counter-attacks", "Stop their plan first — then attack.",
       lessons=['mg_prophylaxis_ideas'], spar=['e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7 f3 O-O Qd2 Nc6 Bc4 Bd7 O-O-O Rc8 Bb3 Ne5'], spar_side='black'),

    # ------------------------------------------------------------------ Level 7 · International Master
    _u("l7_tactics", 7, "tactics", "tactics", "Master tactics", "Sacrifices, quiet moves and in-between moves at master strength.",
       themes=["sacrifice", "quietMove", "intermezzo"]),
    _u("l7_calc", 7, "calculation", "tactics", "Deep calculation", "Long forcing lines at master strength.",
       themes=["veryLong", "mateIn4"]),
    _u("l7_endings", 7, "endgames", "tactics", "Master endgames", "Rook and pawn endgames at master strength.",
       themes=["rookEndgame", "pawnEndgame"]),
    _u("l7_games", 7, "competition", "games", "Your games, deeper", "Fix 60 mistakes from your games.",
       count=60),
    _u("l7_play", 7, "competition", "play", "Serious practice", "30 games against Dron in total, each one reviewed.",
       count=30),

    # ------------------------------------------------------------------ Level 8 · Grandmaster
    _u("l8_tactics", 8, "tactics", "tactics", "Grandmaster geometry", "Clearance, interference, deflection and defence at the top level.",
       themes=["clearance", "interference", "deflection", "defensiveMove"]),
    _u("l8_calc", 8, "calculation", "tactics", "Calculation at the top", "Very long combinations at grandmaster strength.",
       themes=["veryLong"]),
    _u("l8_endings", 8, "endgames", "tactics", "Grandmaster endgames", "Queen, bishop and knight endgames at the top level.",
       themes=["queenEndgame", "bishopEndgame", "knightEndgame"]),
    _u("l8_games", 8, "competition", "games", "Never the same mistake twice", "Fix 100 mistakes from your games.",
       count=100),
]
UNIT_BY_ID = {u["id"]: u for u in UNITS}


def _uci(san_line: str) -> list[str]:
    import chess

    b = chess.Board()
    out = []
    for san in san_line.split():
        out.append(b.push_san(san).uci())
    return out


for _unit in UNITS:  # opening lines as UCI (validated at import — an illegal line fails loudly)
    if _unit["kind"] == "opening_course" and not _unit.get("soon"):
        _unit["lines_uci"] = {k: _uci(v) for k, v in _unit["lines"].items()}
        _unit["spar_uci"] = [_uci(v) for v in _unit["spar"]]


def level_target(level: int) -> int:
    """Rating a tactics theme must reach for a unit at this level to count as mastered."""
    return LEVELS[level]["hi"]


def level_for_rating(rating: float) -> int:
    for i, lv in enumerate(LEVELS):
        if rating < lv["hi"]:
            return i
    return len(LEVELS) - 1
