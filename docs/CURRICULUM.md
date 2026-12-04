# Dron Curriculum — v2 plan

> A chess school that can take anyone from **newbie to strong club player**: it teaches an idea before
> drilling it, builds a real opening repertoire one opening at a time, teaches middlegame plans, and
> adapts every week to the games you actually play.

**Status:** Phases 7a–7g are built (see §12–§15). How to use everything: [USER_GUIDE.md](USER_GUIDE.md).
This v2 plan redefines everything after 7a around one question: *what would a good human coach do next?*

---

## 1. What your games say

From all 434 analysed games (302 Chess.com rapid, 124 Lichess, 8 vs Dron). This is the evidence the
plan is built on.

| Finding | Numbers | What a coach concludes |
|---|---|---|
| Games are decided early | 379 of 434 games contain a blunder; the **median first blunder is move 10** | The first job is not "more tactics", it's **board safety**: checking what's attacked before every move |
| Hanging pieces dominate | **314** hanging-piece mistakes, 198 missed material, 93 missed checks | A dedicated *safety* skill: spot what's loose (yours and theirs) in under 5 seconds |
| Opening and middlegame cost the same | A playable game turned lost **113×** in the opening, **116×** in the middlegame, 40× in the endgame | Openings deserve real study, not just "principles" |
| Endgame mates get missed | 97 missed mates in endgames | Mating patterns + calculation in simplified positions |
| Your openings are narrow and leak | As White you play 1.e4 → Italian / Bc4 lines and score **11%** in the Italian and in 1.e4 e5 2.Nf3 d6 3.Bc4. As Black you play the **Philidor** in ~80 games and score 40–50% (33% after 3.d4). Almost no games against 1.d4 | You need a repertoire you understand *by ideas*, and a plan for 1.d4 |
| Ratings | Chess.com rapid ~770, Lichess ~1150, puzzles 1111, playing 1225 | Course level 2 (Pupil), with gaps from level 1 |

These findings are recomputed automatically every week (§6), so the plan follows you as you improve.

## 2. Principles

1. **Teach before you test.** Every idea starts with a short lesson: what it is, how to spot it, how to set
   it up, how to stop it. Only then come puzzles.
2. **One clear next step.** Wherever you are (Home, Course, a unit), there's one obvious "Continue" button.
3. **A unit is a mini-course with a visible path:** Learn → Guided → Drill → Mix → Test → Use it →
   Remember. You can always see which step you're on.
4. **Your games drive the plan.** Each analysed game updates what you need, and the next week's theme comes
   from your most expensive recent mistakes.
5. **Openings by ideas, not only moves.** Each opening is a small course: plans, pawn structure, traps,
   model games, a line trainer and sparring.
6. **Middlegames get their own school:** pawn structures, plans, piece quality, trades and attack/defence,
   taught with model games and "guess the move".
7. **Spiral and spaced.** Ideas return at higher difficulty in later levels; everything learned comes back
   in review.
8. **Mastery means you keep it and use it.** Not just "solved 12 puzzles".

## 3. How the course is organised (what you see)

```
Course
 ├─ Level 1 … 8                     Newbie → Grandmaster (rating bands; your level is highlighted)
 │   ├─ Tactics & calculation units   e.g. "Safety check", "Forks", "Mate in 2"
 │   ├─ Opening school units          e.g. "Italian Game: ideas", "Your answer to 1.d4"
 │   ├─ Middlegame school units       e.g. "Open files", "Good and bad bishops"
 │   ├─ Endgame units                 e.g. "Opposition", "Lucena & Philidor"
 │   └─ Competition units             e.g. "Your games", "Defending bad positions", clocks, tournaments
 └─ Libraries (open any time)         Openings · Lessons · Endgames · Model games
```

Every unit card shows its path as seven boxes, like a progress strip:

```
[✓ Learn] [✓ Guided] [▶ Drill] [ Mix ] [ Test ] [ Use it ] [ Remember ]
```

Clicking a unit opens the **unit page**: what you'll learn, why it's in your plan (with numbers from your
games), the seven steps, and one **Continue** button that starts the next step.

## 4. The unit path

| Step | What happens | Done when |
|---|---|---|
| **1. Learn** | 3–6 idea cards: the idea, a model position you click through, "how to spot it", "how to set it up", "how to defend it". Short and visual | Cards read; the 1–2 check questions inside answered |
| **2. Guided** | 6–8 easier positions with a **hint ladder**: ① a question ("Which black piece has no defender?") ② the key squares highlighted ③ the piece to move shown. Fewer hints = more credit | 6 solved |
| **3. Drill** | Themed puzzles at your level (Lichess DB), adaptive difficulty | Theme rating ≥ the level target (as in 7a) |
| **4. Mix** | Mixed sets where only some positions contain the idea, plus ideas you learned earlier. Trains *recognition* | ≥ 75% on 12 mixed positions |
| **5. Test** | **Unit test**: 10 positions (8 on theme, 2 decoys), no hints, timed for your format (classical 90 s, rapid 45 s, blitz 20 s). Scored and saved | ≥ 80% |
| **6. Use it** | Play a game against Dron (ideally from a position where the idea appears). Your next analysed games are checked for misses of this idea | ≤ 1 miss of the motif in your last 10 games, or a game where you used it |
| **7. Remember** | A 5-position **retention check** at least 7 days after the test, then spaced review | ≥ 80% |

- **Mastered** = steps 3, 5 and 7 passed, plus step 6 when your games give evidence.
- If a mastered idea starts reappearing in your games, the unit is marked **shaky**. It gets a short
  refresher (2 guided + 1 mixed set), not a restart.
- **Test out:** for a unit you already know, Continue offers "Take the test now". Pass it and steps 1–4
  are skipped.
- For non-tactics units the steps adapt:
  - **Openings:** learn ideas → walk the main line → line trainer → mixed "what's the move here?" → test →
    sparring from the opening → spaced review.
  - **Endgames:** lesson → tablebase practice → test positions → convert in your own games.

## 5. The weekly rhythm (built in 7a, refined)

One **theme unit** per week (usually tactics/calculation, picked from your games), plus one unit each from
openings, middlegame, endgame and competition, moving forward at their own pace. Training days:

| Day | Main block |
|---|---|
| **Learn** | Theme unit: Learn + Guided steps |
| **Practise** | Theme unit: Drill + Mix |
| **Openings** | The current opening unit's next step + line trainer review |
| **Middlegame / Endgame** | Alternate weeks: middlegame unit, or endgame unit |
| **Apply & test** | Theme unit test + a game against Dron + "your games this week" review |

Every day still starts with a safety-check warm-up and spaced review, and ends with calculation (§7, L1–L3).
Skipped days slide. There are 3–7 training days a week, set in Coach settings.

## 6. How Dron adapts to you

| Signal (measured automatically) | What Dron changes |
|---|---|
| Motif tags on your mistakes in the last 14 days (e.g. 9 hanging pieces) | Next week's theme unit; "shaky" flags on mastered units; the warm-up mix |
| Phase where games turn lost (opening / middlegame / endgame) | Which school gets the extra day |
| Openings that lose points, and the move where you leave your repertoire | The opening unit; a "you left your line on move 6" card after each game |
| Unit test scores and retention checks | Next unit, test-out offers, extra review |
| Pace (puzzles to master), retention, fatigue, best hour (learner model) | Set sizes, session length, harder work at your best hour |
| Format & rating goal deadline (profile) | Time limits in tests; how fast the plan pushes |
| Results against Dron | Bot strength (+200–400 above you), and the next sparring positions |

**Weekly letter.** On the first visit each week, a short report:
- what improved (with numbers);
- which mistake cost you most;
- why this week's theme was chosen;
- what to look out for in your games.

**After every game** (imported or against Dron):
- a 3-line summary;
- the step back into the course it suggests ("You hung a knight on move 12: that's this week's theme");
- the mistakes added to review (existing behaviour).

## 7. The curriculum, level by level

★ = exists today. **New** = to be written in the phase shown in brackets.

### Tactics & calculation school

| Level | Units |
|---|---|
| **1 Newbie** | **Safety check** (new, 7b): what's attacked, what's defended, count attackers vs defenders · Free pieces ★ · Forks ★ · Mate in 1 ★ · **Checks-captures-threats routine** (new, 7b) |
| **2 Pupil** | Remove the defender ★ · Passed pawns & promotion ★ · Back-rank & mate in 2 ★ · **Double attack & queen forks** (new, 7b) · **Pins: the basics** (new, 7b) |
| **3 Specialist** | Pins & skewers ★ · Discovered attacks ★ · Trapped pieces ★ · Three-move combinations ★ · **Desperado & in-between captures** (new) |
| **4 Expert** | Deflection & attraction ★ · Mating patterns I ★ · Mating attacks ★ · **Overloading** (new) · **Defensive tactics: find the only move** (new) |
| **5 Candidate Master** | Clearance & interference ★ · Mating patterns II ★ · Quiet moves ★ · Zugzwang ★ |
| **6+** | Sacrifices ★ · Attacks on both wings ★ · Long combinations ★ · master-level sets ★ |

### Opening school

The opening school has two parts: **what every player needs**, and **your repertoire**.

| Level | Units |
|---|---|
| **1** | Opening principles ★ · Classic traps ★ · **Open games: the first 5 moves for both sides** (new) |
| **2** | Your first three openings (§8): **Italian + Fried Liver**, **Caro-Kann Classical**, **King's Indian setup**. Ideas, main line to move 6–8, and the traps in each |
| **3** | Answers to every common reply: **Smith-Morra**, **London + Jobava**, Caro-Kann sidelines, **Evans Gambit**, **French Advance / Milner-Barry** · main lines to move 10 · Tal model games |
| **4** | **Vienna Gambit**, **150 Attack**, Scandinavian, **Sicilian Dragon** · the attacking middlegames your openings lead to · repertoire to move 12–15 |
| **5–6** | Bronstein-Larsen Caro-Kann · sidelines and move orders · opponent preparation |

### Middlegame school: attack first (Tal style)

Built around how you want to play. Attack comes first, with just enough positional and defensive basics to
make the attacks work and to survive the counter-attacks.

| Level | Units (all new) |
|---|---|
| **2** | **Development and the initiative**: why gambits work · **Attacking the uncastled king** (f7/f2, open e-file) · Open files and rooks · ★ "Plans after the opening" |
| **3** | **The Greek gift (Bxh7+)** · **Sacrifices on f7/f2** · Pawn storms · Trades ★ (when trading kills your attack, and when it wins) |
| **4** | **Opposite-side castling races** · **The exchange sacrifice** (…Rxc3, Rxf6) · Open lines against the king (h-file, g-file) · Defending ★ (surviving their attack) |
| **5** | **Sacrifices for the initiative** (Tal's speculative sacrifices: when they work) · Weak squares around the king · the minimum positional basics: outposts, good/bad bishops, pawn breaks |
| **6** | Converting an attack into a won endgame · Prophylaxis against counter-attacks · Pawn structures from your openings (Caro-Kann, King's Indian, Dragon) |

Formats used here:
- an idea lesson;
- **guess-the-move** through a model game (score against the master move, with engine tolerance);
- a **plan quiz** (pick the right plan of three; the engine grades the candidate moves);
- sparring from a typical position against Dron.

### Endgame school

| Level | Units |
|---|---|
| 1 | Basic checkmates ★ |
| 2 | King & pawn basics ★ · Pawn endgames ★ · **Mate in simplified positions** (new, aimed at your 97 missed endgame mates) |
| 3 | Opposition & fortresses ★ · Rook endgames in practice ★ |
| 4 | Lucena & Philidor ★ · Converting winning endgames ★ (from your games) |
| 5–6 | Technique ★ · Zugzwang ★ · Minor-piece and queen endgames ★ · B+N mate ★ |

### Competition school

| Level | Units |
|---|---|
| 1–2 | Learn from your games ★ · Play & review ★ · **Blunder-check before you move** (new; the safety routine at game speed) |
| 3 | Saving bad positions ★ · **Using your clock** (7e) |
| 4+ | Mistake hunt ★ · Tournament practice ★ · tournaments, opponent prep, event mode (7e) |

## 8. Your repertoire (chosen 30 Nov 2026)

**Your style:** you don't enjoy slow positional chess. You want to play like **Mikhail Tal**: traps,
sacrifices, initiative and attacks on the king. Every choice below is the sharpest line that is still sound
enough to rely on at club level.

> **An honest note.** No opening gives an edge against *everything*: sound defences equalise with perfect
> play. What sharp openings give you is *practical* chances: positions where the natural move loses,
> traps that club players fall into, and early initiative. The course teaches you the traps, the attacking
> plans, and what to do when the opponent knows the line.

Each opening is a mini-course with the same seven-step path as tactics units (§4):
1. **Ideas:** structure, attacking plans, typical sacrifices.
2. **Guided walk** through the main line.
3. **Line trainer:** your repertoire tree, drilled with spaced repetition (exists today).
4. **Mix:** "what's the move here?" across all your openings.
5. **Test.**
6. **Use it:**
   - sparring from the opening's key position against Dron;
   - after each game, "you left your line on move N".
7. **Remember:** spaced review.

Every opening also has a **traps** unit and **model games** with guess-the-move (Tal's games where possible).

### White

**First move: 1.e4.** Then, to add the London you asked for, **1.d4 as a second system**.

| Against | Your line | Why it fits you | Traps & key ideas taught |
|---|---|---|---|
| **1…e5 2…Nc6 3…Bc5** | **Italian: Giuoco Piano with c3 + d4**, the Møller Attack (…Bb4+ 7.Nc3!? Nxe4 8.O-O Bxc3 9.d5) | You already play the Italian; this version sacrifices material for a king hunt | Møller Attack sacrifices · Greco ideas · Légal ★ · Blackburne Shilling ★ |
| **…the same, as a gambit** | **Evans Gambit** (4.b4 Bxb4 5.c3 Ba5 6.d4) | Tal-style: a pawn for a huge centre and lead in development | Fast development, the c3-d4 centre, attacks on f7 |
| **1…e5 2…Nc6 3…Nf6** | **Two Knights: 4.Ng5** | The **Fried Liver** (…Nxd5? Nxf7!) wins at club level; the main line 5…Na5 needs exact play from Black | Fried Liver · the Traxler counter-attack (and how to survive it) |
| **1…e5 2…d6** (Philidor) | **3.d4 and the Lion lines** | You scored **11%** in these positions as White: this unit fixes that | Sacrifices on f7 against …Nd7 setups |
| **Your third opening: the Vienna Gambit** (1…e5 2.Nc3 Nf6 3.f4) | A second sharp weapon against 1…e5, used to surprise opponents who know the Italian | Open f-file attacks, sacrifices on f7 | Vienna traps · the …Nxe4 lines |
| **1…c5** (Sicilian) | **Smith-Morra Gambit** (2.d4 cxd4 3.c3) | A pawn for development and open lines: pure Tal | **Siberian trap ★** · Nd5 and e5 breaks · Rd1 pressure |
| **1…e6** (French) | **Advance 3.e5 with the Milner-Barry Gambit** | Sacrifice d4 for a kingside attack | Bxh7+ (Greek gift) patterns · the Milner-Barry sacrifice |
| **1…c6** (Caro-Kann) | **Fantasy Variation 3.f3** | Sharp and unusual; Caro players dislike it | Fast e4-e5 / f4 attacks |
| **1…d5** (Scandinavian) | **3.Nc3, then Bc4 and a fast attack** | Gain time on the queen | Queen traps on a5 |
| **1…d6 / 1…g6** (Pirc / Modern) | **150 Attack** (Be3, Qd2, h4-h5) | A direct pawn storm on the king | Bh6 + h-file mating patterns |
| **1.d4 system: London**, attacking version | **London System** (Bf4, e3, Bd3, Nbd2) **plus the Jobava London** (Nc3 + Bf4) for sharper play | Asked for; the Jobava turns the quiet London into an attacking weapon | h4-h5 storms, Ne5 + Qf3 attacks, Bxh7 ideas |

### Black

| Against | Your line | Why it fits you | Traps & key ideas taught |
|---|---|---|---|
| **1.e4, first weapon** | **Caro-Kann**. Main line: Classical 4…Bf5. Attacking option: **Bronstein-Larsen 4…Nf6 5.Nxf6+ gxf6** (open g-file against White's king) | You want to learn it; it's solid enough to learn at the start, and the Bronstein-Larsen gives you attacking chances | The smothered-mate trap (…Nd7 + …Ngf6?? Nd6#) to **avoid** · counter-attacks with …c5 against the Advance |
| Caro-Kann sidelines | **Advance:** 3…Bf5 + …c5 · **Exchange:** …Nc6 + …Qc7 · **Fantasy:** 3…e6 | One plan per line, not memorisation | — |
| **1.e4, second weapon (Level 4+)** | **Sicilian Dragon** (…g6, …Bg7), facing the Yugoslav Attack with …Rc8, …Ne5-c4 and the **…Rxc3 exchange sacrifice** | The most Tal-like defence: both sides attack, you sacrifice | …Rxc3 sacrifices · race calculation · traps for White's h4-h5 |
| **1.d4 / 1.c4 / 1.Nf3 / London** | **King's Indian setup**: …Nf6, …g6, …Bg7, …O-O, …d6, then …e5 (or …c5 against the London) | The **simple setup** you asked for: the same first moves against almost everything, leading to the most famous kingside pawn storm in chess (…f5-f4-g5) | The Mar del Plata attack · …Nh5xf4 against the London · traps against early Bg5 |

**What changes from today:**
- **As White:** you keep the Italian and learn it properly. The Vienna Gambit, the attacking London and the
  anti-Sicilian/French/Caro lines are added over time.
- **As Black:** the Philidor (40–50% today) is replaced by the **Caro-Kann**. Your Philidor experience isn't
  wasted: it teaches you what to do as White against it.
- **Against 1.d4:** the **King's Indian setup** fills your biggest gap (almost no games against 1.d4 so far).

**Order of learning** (one opening unit at a time, alongside the weekly theme):
1. Italian main line + Fried Liver *(Level 2)*.
2. Caro-Kann Classical *(Level 2)*.
3. King's Indian setup *(Level 2)*.
4. Smith-Morra *(Level 3)*.
5. London + Jobava *(Level 3)*.
6. Caro-Kann sidelines *(Level 3)*.
7. Evans Gambit *(Level 3)*.
8. French Advance / Milner-Barry *(Level 3)*.
9. Vienna Gambit *(Level 4)*.
10. Pirc 150 Attack and Scandinavian *(Level 4)*.
11. Sicilian Dragon *(Level 4–5)*.
12. Bronstein-Larsen Caro-Kann *(Level 5)*.

## 9. Content: how lessons get written and checked

- **Lessons** are data in Python, like `lessons.py` today, with step types: `text`, `walk` ★, `play` ★,
  `judgment` ★, `puzzles` ★, plus new ones:
  - `cards` (idea cards with a check question);
  - `spot` (click the squares or pieces: "which pieces are hanging?");
  - `hint_puzzle` (the hint ladder);
  - `guess` (guess-the-move through a game);
  - `plan_quiz`;
  - `spar` (play from a position with a goal).
- **Safety-check exercises are generated, not hand-written.** From real positions in the puzzle DB and
  your games, python-chess finds every hanging or under-defended piece. "Click everything that's loose"
  then has an exact answer. This means unlimited practice for your biggest weakness.
- **Hints are generated** from the puzzle's solution and theme:
  - the question comes from the theme;
  - the highlight shows the target squares and pieces the first move attacks;
  - the final hint is the piece that moves.
- **Validation scripts** (`scripts/validate_*`):
  - every lesson line is legal;
  - every "best move" is confirmed by Stockfish;
  - every endgame result is confirmed by the tablebase;
  - every trap really wins.
- **Model games:**
  - **Source:** classic master games from the Lichess Masters database (moves only; Dron writes its own notes).
  - **Notes:** short and grounded in engine facts. The local AI may phrase them, behind the existing
    grounding guard.
  - **Licence:** game moves are facts, not copyrighted text. We copy no published annotations.
- **Volume target:**

| Level | Teaching units |
|---|---|
| 1–3 | ~45 |
| 4–6 | ~60 |
| Openings (rows in §8, simple column first) | ~25 |

  That's roughly 130 teaching units in total, built level by level so you always have the next one ready.

## 10. Build phases (v2)

| Phase | What you get | Size |
|---|---|---|
| **7b — Teaching engine** | Unit page with the 7-step path and one Continue button · idea-card lessons (`cards`) · **hint-ladder** guided puzzles · generated **safety-check** (`spot`) exercises · scored **unit tests** and **retention checks** (new `assessments` table) · 4-part mastery with shaky/refresher · test-out · **game-driven adaptation** (motifs → theme, shaky flags) · **weekly letter** · post-game "back to the course" card · Learn-step content for the Level 1–2 tactics units (Safety check, Free pieces, Forks, Mate in 1, Remove the defender, Promotion, Back-rank & mate in 2, Double attack, Pins basics, Checks-captures-threats) | L |
| **7c — Opening school** | Your repertoire from §8 as opening units with the seven-step path · the first three openings fully written (Italian + Fried Liver, Caro-Kann Classical, King's Indian setup) with traps and lines · repertoire tree seeded from these lines · line trainer + "what's the move here?" mix · sparring against Dron from each opening's key position · "you left your line on move N" after each game · Philidor retired from your Black repertoire (kept as a White-side unit) | L |
| **7d — Middlegame school** | Attack-first units (§7): Greek gift, f7 sacrifices, opposite-side races, the exchange sacrifice · model-game viewer with guess-the-move (Tal games) · sparring from attacking positions · the minimum positional and defensive basics | L |
| **7e — Competition** | Clock mode, time-use chart, 5-round tournament simulator, opponent prep, event mode | M |
| **7f — Assessments & motivation** | Placement test, level exams and promotion, monthly skills radar, Dron Rounds weekly contest | M |
| **7g — Levels 3–6 content** | Remaining tactics/endgame learn steps, middlegame Levels 5–6, classical/sharp opening columns | L |

Recommended order: **7b → 7c → 7d → 7e → 7f → 7g.**
- 7b fixes the "just puzzles" feeling everywhere at once, and targets your biggest leak (safety, move 10).
- 7c then builds your repertoire on top of that teaching engine.

### 7b in detail (the next build)

1. **Data**
   - `assessments` table (unit tests, retention checks, refreshers);
   - `unit_steps` table (per-unit step state and timestamps);
   - motif → unit map (`hanging_piece` → Safety check / Free pieces, `missed_fork` → Forks, `missed_mate` →
     Mate in 1/2 and endgame mates, `missed_check` → Checks-captures-threats, `allowed_mate` → Back-rank…).
2. **Backend**
   - step engine: next step, completion rules, test-out;
   - test builder: 8 theme + 2 decoys, time limit by format;
   - hint generator;
   - safety-check generator (python-chess attack maps);
   - adaptation job after each analysed game (shaky flags, motif counts);
   - weekly letter;
   - the planner uses unit steps: Learn day = Learn + Guided, Practise = Drill + Mix, Apply = Test + Use it.
3. **Frontend**
   - unit page;
   - 7-box path on Course cards;
   - lesson cards;
   - hint-ladder puzzle mode;
   - spot-the-loose-pieces board;
   - test runner with timer and score screen;
   - weekly letter on Home;
   - "back to the course" card on game review.
4. **Content:** the 10 Learn lessons listed in the 7b row, written and validated.
5. **Done when:**
   - a Level 1–2 tactics unit can be taken from Learn to Remember entirely in the app;
   - a game with a hanging piece changes next week's plan;
   - a mastered unit can turn shaky and get its refresher;
   - nothing existing breaks: sessions, review, puzzles, play.

## 11. Decisions

**Answered (30 Nov 2026):**
- **Style:** sharp, Tal-like.
- **White:** the Italian plus the London, and one more opening (the Vienna Gambit, see below).
- **Black against 1.e4:** the Caro-Kann first, then the Sicilian (Dragon).
- **Against 1.d4:** a simple setup (the King's Indian setup).

**Defaults chosen for you (change any time):**
1. **Third White opening: the Vienna Gambit.** The alternative is the King's Gambit: even more Tal-like,
   but riskier against prepared opponents.
2. **Sicilian:** the **Dragon** (sharpest, with exchange sacrifices). The alternative is the Najdorf: also
   sharp, but much more theory.
3. **Pace:** training days per week and minutes per day (Coach settings).

## 12. What 7a shipped

- `backend/app/curriculum.py`: 8 levels and 55 units across six tracks.
  - The 31 original modules kept their ids, so earlier progress carries over.
  - New units are backed by real Lichess puzzle themes.
  - Two themes were added to `themes.py`: `long` and `veryLong`.
- `backend/app/syllabus.py` is now the course engine:
  - placement by rating into a level;
  - mastery measured against the level's target rating;
  - gaps pulled in from earlier levels, previews from the next level for empty tracks;
  - unit history in the `curriculum_progress` table.
- `backend/app/planner.py`:
  - week plans (`week_plan` table, one unit per slot);
  - day sequences for 3–7 days a week, with sliding days;
  - the 10 / 20 / 50 / 20 day shape;
  - interleaved warm-ups and mixed sets;
  - a day counts as done when its main block is finished.
- **API:**
  - `/api/course`;
  - `/api/today` gains `level` and `week`;
  - the profile gains `days_per_week`, `format`, `goal_date`, `event_name` and `event_date`.
- **UI:**
  - Course page (level tabs plus unit table);
  - week box on Home and Course;
  - day names on sessions;
  - new Coach settings questions;
  - rank colours matching the 8 levels.

## 13. What 7b shipped

- **The seven-step path** (`backend/app/teaching.py`) for tactics and safety units:
  - Learn → Guided → Drill → Mix → Test → Use it → Remember.
  - The new mastery rule: drill + test + retention, plus your games when they give evidence.
  - Shaky units with a refresher, and test-out (passing the test skips steps 1–4).
- **Content** (`backend/app/teaching_content.py`):
  - Learn cards with check questions for 9 units: Safety check (with the checks-captures-threats routine), Free pieces, Forks, Mate in one, Remove the defender, Passed pawns & promotion, Back-rank & mate in two, Double attacks, Pins basics.
  - Worked examples are real puzzle positions, narrated move by move from the position itself.
  - Checked by `python -m scripts.validate_teaching`.
- **New units:** `l1_safety` (Safety check: generated "click every loose piece" positions), `l2_double`, `l2_pins`.
- **Hint ladder:** a question from the unit's idea, then the key squares, then the piece to move. Credit scales with the hints you use.
- **Tests** (`assessments` table):
  - 8 on-theme positions plus 2 decoys, timed to your format;
  - a slow correct answer doesn't count;
  - missed puzzles go into review;
  - retention check 7 days later;
  - refresher for shaky units.
- **Adapting to your games:**
  - motif tags on your recent mistakes raise the units that fix them;
  - each unit's "Use it" step reads your last 10 games;
  - game reviews show "Back to the course" links;
  - a weekly letter appears on Home.
- **Planner:**
  - Learn day = Learn + Guided; Practise day = Drill + Mix; Apply day = Test (or retention / refresher) + a game.
  - A shaky unit's refresher replaces the warm-up.
- **UI:**
  - unit page (why it's in your plan, the path, one Continue button, "I know this — test me");
  - path boxes in the Course table;
  - lesson player with quizzes and examples;
  - guided puzzles, spotting trainer, test runner with clock and result screen.

## 14. What 7c shipped

- **Opening units** (kind `opening_course` in `curriculum.py`): all 13 openings from §8 are in the course.
  - Ready now (Level 2): **Italian Game (attacking)**, **Caro-Kann Defence** and the **King's Indian setup**.
  - The other 10 show as "Coming soon". They don't block level progress and aren't scheduled.
  - The old "repertoire size" units were removed.
- **The seven steps for openings** (`backend/app/opening_school.py`):
  1. **Learn:** the unit's lessons.
  2. **Guided:** play every line with hints. Starting this step adds the lines to your repertoire tree, which replaced your old Black 1…e5 with the Caro-Kann.
  3. **Drill:** the line trainer (spaced repetition): 90% of your moves recalled twice.
  4. **Mix:** "What's the move here?" across your learned openings, 75% of 10 to pass.
  5. **Test:** 10 positions from your lines, timed.
  6. **Use it:** 2 sparring games against Dron from a key position, or real games played after you started the unit where you stayed in the line.
  7. **Remember:** a retention check 7 days after the test.
- **Lessons** (`backend/app/opening_lessons.py`, checked by `scripts.validate_lessons`):
  - Italian: the attacking plan (Møller Attack);
  - Two Knights: 4.Ng5 and the Fried Liver (with 5...Na5 and the Traxler);
  - Caro-Kann ideas with the Advance, Exchange, Panov, Fantasy and Two Knights;
  - the Caro-Kann smothered-mate trap to avoid;
  - the King's Indian setup (Mar del Plata, and answers to the London, the fianchetto and the Sämisch).
- **Lines:**
  - 5 Italian, 6 Caro-Kann and 4 King's Indian lines, all legal.
  - Key positions checked with Stockfish: the Fried Liver is +1.4 for White and the Møller Attack is about equal.
- **Planner:** on Openings day you work through the opening unit's own path, two steps at a time.
- **UI:**
  - a "Your lines" table on opening unit pages;
  - a line trainer;
  - the "What's the move?" quiz;
  - opening test positions;
  - sparring that starts a game against Dron from your line, with your colour already chosen.

## 15. What 7c (complete) – 7g shipped

- **7c:**
  - 14 opening units, all with content (`opening_lessons.py`, `opening_lessons_more.py`);
  - second weapons (`weapon=True`) are drilled with their own line quiz and never seeded into the repertoire tree;
  - clash-checked: no two main-repertoire lines disagree on your move in the same position.
- **7d:**
  - `middlegame.py` (model-game progress, Stockfish-graded guesses, idea units);
  - `middlegame_lessons.py`;
  - `model_games.py`, with 7 games validated move by move;
  - 11 strategy-track units from Level 2 to Level 6.
- **7e:** `competition.py` (time use, tournaments, opponent prep, event mode, safety check), plus clock columns
  on `play_games`.
- **7f:** `assessments.py` (placement, level exams, monthly radar, Dron Rounds), plus promotion and streak freeze.
- **7g:** `teaching_content_more.py`, with Learn content for the remaining 24 seven-step units.
- **Revamp:**
  - grouped Course table, promotion rule, next-up list;
  - grouped Profile tools;
  - `planner.replan()` after course changes;
  - the in-app Guide.
