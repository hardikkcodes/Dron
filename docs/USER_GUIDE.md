# Dron user guide

Dron is a free, private chess coach that runs on your own computer. It studies your games, builds a course
around what you actually need, teaches each idea before drilling it, and adapts every week.

This guide covers everything in Dron. The fastest way to start is **Home → Start session**.

---

## 1. Getting started

- **Start Dron:**
  - Windows: run `.\start.ps1` in the project folder.
  - Mac/Linux: run `./start.sh`.
  - Then open **http://127.0.0.1:8000**. Installing on a new computer is covered in [README.md](../README.md).
- **First visit — onboarding:**
  1. Connect your Lichess and/or Chess.com username.
  2. Dron imports **all** your games and analyses every one with Stockfish. This can take a while; the
     progress bar shows the time left.
  3. You answer a few visual questions: openings you play, endgames and tactics you know, what you struggle with.
  4. Dron builds your course.
- **Set your name and picture:** **Profile** → *[add your name]* and *Upload photo*.

## 2. The screen

| Part | What it does |
|---|---|
| **Header** | The Dron logo (back to Home), and your name and picture (opens Profile) |
| **Menu** | **Home · Course · Play · Profile**, plus quick links **Puzzles**, **Games** and **Guide** on the right |
| **Tip bar** | One chess tip at a time. ◀ ▶ step through them, it changes every 9 seconds (hover to pause), and **All tips »** opens all 28 tips with the reason behind each |
| **Footer** | Your local time |

On a phone the menu scrolls sideways, and everything else stacks into one column.

## 3. Home: your day

Home answers one question: **what should I do today?**

- **Dron's message:** a short note about today, written by the local AI coach if it's installed.
- **Week box:** shows the theme of the week and a **day strip** (Learn → Practise → Openings → Endgame & strategy
  → Apply & test). ✓ means done; ▶ means today.
- **Dron's letter:** a weekly note with your numbers. It says what improved, which mistake costs you most, and
  why this week's theme was chosen.
- **Today's session:** a table of steps. Press **Start session** and Dron runs them one after another.
  - Steps marked *optional* are a bonus.
  - The day counts as done once its main steps are finished.
  - Press **Exit** at any time; your progress is kept.
- **This week's units:** click one to open its unit page.
- **Sidebar:**
  - your rank and ratings;
  - your level progress;
  - your streak and how many games have been analysed, shown as an old-style hit counter;
  - quick links.
- **Promotion banner:** appears after you pass a level exam.

## 4. The weekly rhythm

Each week has **one theme** (a tactics or calculation unit chosen from your recent mistakes), plus one unit
each for openings, calculation, endgames, strategy and competition.

| Day type | Main work |
|---|---|
| **Learn** | The theme unit's lesson and guided practice |
| **Practise** | Drill and a mixed recognition set |
| **Calculation** | Calculation unit (6–7 day weeks) |
| **Openings** | Your current opening unit's next steps, plus the line trainer |
| **Endgame & strategy** | Alternate weeks: endgame or middlegame unit |
| **Apply & test** | The unit test (or retention check) and a game against Dron |
| **Review** | A lighter day: reviews and a mixed set (7-day weeks) |

**How days and sessions work:**
- **Every day has the same shape:**
  - a warm-up of ideas you already know (or a *refresher* if a mastered idea came back in your games);
  - spaced review;
  - the main block;
  - calculation;
  - an optional bonus.
- **Skipped days slide.** If you miss Tuesday, Wednesday becomes Tuesday's day, so nothing piles up. When the
  week's days are done, the remaining days are *free days*.
- **Days per week** (3–7) and **minutes per day** are set in *Profile → Coach settings*.
- **Extra session:** after finishing today, **Build an extra session** gives you the next day's work.

## 5. The Course

**Course** in the menu shows the whole programme.

- **8 levels**, named after Codeforces ranks: Newbie (<1000), Pupil (1000–1200), Specialist, Expert,
  Candidate Master, Master, International Master and Grandmaster (2200+). Your level comes from your ratings,
  or from the placement test if you take it.
- **6 tracks** per level: Tactics, Calculation, Openings, Strategy (middlegame), Endgames and Competition.
- **The units table** is grouped by track. Each row shows the unit's 7-step path, its progress and its status:
  Not started, In progress, Mastered, or Coming soon.
- **Tags on units:**
  - **this week:** in your current week plan;
  - **gap from level N:** an earlier unit your games say you still need;
  - **preview of level N:** borrowed from the next level when a track is empty at yours;
  - **tested out:** you passed the test without doing the earlier steps;
  - **quick check:** you said you know it, so only a short check is needed;
  - **shaky:** you mastered it, but it's showing up in your games again.
- **Promotion:** master every unit of your level, **or pass the level exam** (see §11). The promotion box links
  straight to the exam.
- **Next up:** the three units Dron recommends next.
- **Library:** Opening library (every move explained), Model games, Lessons, Openings explorer, Endgames.

## 6. A unit, step by step

Click any unit to open its **unit page**. It shows why the unit is in your plan, its seven steps, and one
**Continue** button that always starts the next step.

| Step | What you do | Done when |
|---|---|---|
| **1. Learn** | Idea cards with a check question, then worked examples from real games (step through them move by move) | Lesson finished |
| **2. Guided** | Easier positions with a **hint ladder**: ① a question, ② key squares circled, ③ the piece to move. Fewer hints = more credit | 6 solved |
| **3. Drill** | Puzzles of this theme at your level | Theme rating reaches the level's target |
| **4. Mix** | This idea hidden among others: you must *recognise* it | 75% of 12 |
| **5. Test** | 10 positions (2 are decoys), no hints, timed for your format. A slow correct answer doesn't count | 80% |
| **6. Use it** | Your own games: Dron checks your last 10 games for misses of this idea | At most 1 miss |
| **7. Remember** | A 5-position retention check, opened 7 days after you pass the test | 80% |

- **I know this — test me:** take the test straight away. Passing it skips steps 1–4.
- **Shaky units:** if a mastered idea starts showing up in your mistakes again, the unit turns *shaky*. A short
  refresher appears in your warm-up until you pass it.
- **Other unit types** (endgame lessons, conversions, play, games) show a checklist and a **Practise now** button.

### The Safety check unit
This is your most important habit. You'll see real positions and **click every loose piece**, yours and theirs.
A piece is *loose* if it's attacked and either has no defender, or is attacked by a cheaper piece. Kings and
pawns don't count.

## 7. The opening school

### Studying an opening (start here if you're new)
**Course → Library → Opening library**, or the **Study the theory** button on any opening unit.

1. Openings are grouped into **your White repertoire**, **your Black repertoire** and **second weapons**. Start with the Level 2 ones.
2. Each opening opens with an **overview**, its **key ideas** and the **beginner mistakes** to avoid.
3. Pick a **line** (tabs above the board). Press **Next ▶** (or the → key) to step through it.
   - **Every move is explained**: what it does and why. Your moves are highlighted in blue.
   - Click any move in the list to jump to it.
   - The first screen says what the line is about. The last one says **your plan from here**.
4. **Practise this line** opens the guided trainer for that line only.
5. **Play from here vs Dron** starts a game from the position on the board, with your colour already chosen.

### Practising a line (the guided trainer)
- You play your side; Dron plays the other. After every move, its explanation appears.
- **Hints come in two steps**: first **the idea** (what the move should achieve), then **the piece** to move.
- If you play a different move, Dron says it isn't the line and repeats the idea, so you can work it out.
- When the line is done, you see **your plan from here**.

### The opening units
Every opening is a unit with the same seven steps, adapted to openings:

1. **Learn:** lessons with board walkthroughs, then you play the moves yourself.
2. **Guided — play the lines:** play your side of every line, with a Hint button. Starting this step **adds the
   lines to your repertoire tree**.
3. **Drill — line trainer:** spaced repetition of your moves. It's done when 90% have been recalled twice.
4. **Mix — "What's the move here?":** positions from all the openings you've learned, one try each.
5. **Test:** 10 positions from your lines, timed.
6. **Use it:** 2 games in the opening. That can be **sparring** (play on against Dron from the opening's key
   position, with your colour chosen for you) or real games where you stay in your line.
7. **Remember:** a retention check a week later.

**Your repertoire:**

| You play | Openings |
|---|---|
| **White (1.e4)** | Italian (Møller Attack, Fried Liver) · against the Philidor (3.d4 and the Qd5 trap) · Smith-Morra Gambit · French Advance + Milner-Barry · Fantasy against the Caro-Kann · 150 Attack against the Pirc/Modern · against the Scandinavian |
| **Black vs 1.e4** | Caro-Kann (Classical, plus answers to the Advance, Exchange, Panov, Fantasy and Two Knights) |
| **Black vs 1.d4 / c4 / Nf3 / London** | King's Indian setup |
| **Second weapons** | Evans Gambit · Vienna Gambit · London System + Jobava · Sicilian Dragon · Caro-Kann Bronstein-Larsen |

**Second weapons** use different moves from your main repertoire (for example 4.b4 instead of 4.c3), so
they're trained on their own and never overwrite your main tree. Their Drill step is a line quiz instead of
the line trainer.

**After each game**, the game review shows whether you or your opponent left your prep first.

## 8. The middlegame school (attack first)

Built for an attacking, Tal-style player:

| Level | Units |
|---|---|
| 2 | Development and the initiative · Attacking f7 and the uncastled king |
| 3 | Greek gift & kingside sacrifices · King hunts · Plans after the opening |
| 4 | Opposite-side castling races · The exchange sacrifice · Hunting the exposed king · Trading |
| 5 | Sacrifices for the initiative · Positional basics for attackers |
| 6 | Converting an attack · Prophylaxis against counter-attacks |

**Idea units** have three steps:
1. **Learn:** the lessons.
2. **Guess the move** through a model game: score 60% or more.
3. **Sparring:** one game against Dron from the key position.

**Pattern units** (f7, Greek gift, exposed king) are full seven-step units with puzzles.

### Model games and guess-the-move
**Course → Library → Model games**, or *Profile → Model games*. There are seven classic attacking games:
the Opera Game, the Evergreen Game, the Immortal Game, Lasker–Thomas, Réti–Tartakower, Rubinstein's Immortal
and Marshall's "gold coins" game.

- You play the attacker. The opponent's moves are played for you.
- Before each of your moves, make your guess. Stockfish grades it against the master's move:

| Your guess | Credit |
|---|---|
| The master's move | 1 |
| Another move within 0.5 pawns of it | 0.75 |
| Within 1.5 pawns | 0.25 |
| Anything else | 0 |

- Notes explain the key moments.

## 9. Endgames

The endgame track mixes three kinds of work:
- **Lessons checked against the tablebase:** basic mates, king & pawn, opposition, Lucena & Philidor,
  technique, minor-piece mates. You play against perfect defence.
- **Themed puzzle units:** pawn, rook, minor-piece and queen endgames.
- **Converting your own winning endgames** from your games.

All of it is also open any time in **Course → Library → Endgames**.

## 10. Playing Dron

**Play** in the menu.

- **Strength:** *Auto* plays 200–400 points above your playing strength, adjusted by your last results. Or set
  the strength yourself.
- **Colour and time control:**
  - choose white, black or random;
  - choose a time control: **No clock**, 5+3, 10+0, 10+5, 15+10, 30+0 or 30+20;
  - with a clock, both clocks tick, increments are added, and you lose if your time runs out.
- **Safety check (recommended):** before each of your moves, Dron warns you if the move would leave one of your
  pieces loose or allow mate in one. Choose **Take it back** or **Play it anyway**. Turn it off once the habit
  is automatic.
- **After the game:**
  - the game is analysed within a minute or two;
  - **Fix them now** turns your mistakes into positions to solve, and they also join your review queue;
  - timed games show a **time-use chart**: one bar per move, with mistakes coloured, plus what it means (fast
    blunders, time-trouble mistakes, long thinks on easy moves).

## 11. Compete

### Tournament
*Profile → Tournament*, or the Home quick link.

- **Format:** 5 rounds against Dron's bots at a time control you choose, alternating colours.
- **Pairing:** a win makes the next opponent stronger and a loss makes them weaker, like a Swiss.
- **Playing a round:** press **Play round N**. The game opens on the Play page with a *Tournament · round N*
  label.
- **The report at the end:**
  - your score and **performance rating**;
  - accuracy per round;
  - where your games turned (opening, middlegame or endgame);
  - losses on time;
  - links to review each game.

### Opponent preparation
*Profile → Opponent prep.*

1. Pick Lichess or Chess.com and type your next opponent's username. Dron reads their last 60 public games;
   nothing is saved.
2. You see:
   - their first moves as White and their replies to 1.e4;
   - their main openings and how they score;
   - **which of your opening units to review**, with links.

### Event mode
Enter your next tournament's **name and date** in *Profile → Coach settings*. Within 14 days of the event:
- the week switches to **event mode**: no new theory, more opening review, sharpening and play at your time
  control;
- the last day before the event is a light review day;
- the week box shows the countdown.

## 12. Assessments & motivation

*Profile → Assessments*, or the Home quick link *Dron Round & assessments*.

| Assessment | What it is | What it gives you |
|---|---|---|
| **Placement test** | 20 positions in 5 difficulty bands | Your starting level: the highest band where you score 60% or more. It overrides the rating estimate for 4 months |
| **Level exam** | 20 positions from your current level at its target rating | **Pass 75% → promotion** to the next level, even if some units are still open |
| **Monthly skills check** | 30 positions across six skills: tactics, calculation, endgames, defence, board safety and your openings | A **radar chart**, compared with last month |
| **Dron Round** | A weekly contest: the same 10 puzzles all week, rising difficulty, one attempt | Points (harder and faster = more), and a **contest rating** with its own history |

- **Streak and streak freeze:** your streak counts days you trained. **One missed day per week is forgiven**
  automatically.

## 13. Everyday tools

| Tool | Where | What it's for |
|---|---|---|
| **Free puzzles** | Menu → Puzzles, or Profile → Free puzzles | Any theme; adaptive difficulty; **Why?** explains the best move and why yours wasn't |
| **Review queue** | Profile → Review queue | Spaced repetition (FSRS) of your game mistakes and missed puzzles |
| **Opening library** | Course → Library → Opening library | Every opening you're learning, explained move by move |
| **Chess tips** | Tip bar → All tips, or Profile → Chess tips | 28 rules of thumb, each with the reason it works |
| **Openings explorer** | Course → Library → Openings | Master and club statistics, your own results per move, adding lines to your repertoire, the line trainer |
| **Lessons** | Course → Library → Lessons | Every lesson: openings, traps, middlegame, defence |
| **Analysis board** | Profile → Analysis board | Engine lines for any position or FEN |
| **Games** | Menu → Games | Import more games and open a full review: accuracy, eval graph, critical moments, "Back to the course" links |
| **Skills** | Profile → Skills | Your rating for every puzzle theme |

## 14. Profile & settings

- **Profile page:**
  - your name in rank colour, your ratings and totals;
  - your picture;
  - *How you learn*: pace, memory and fatigue, measured from your training;
  - **Board & sound**: four board themes and move sounds.
- **Coach settings:**
  - level, minutes per day, **training days per week**, focus areas;
  - rating goal and date;
  - **what you're training for** (over the board / online, time control);
  - **next tournament** (event mode).
- **Your data** lives in `%LOCALAPPDATA%\ChessTrainer` on Windows (`~/ChessTrainer` on Mac/Linux). To back up
  or move your progress, copy that folder.

## 15. How Dron adapts to you

| What Dron measures | What changes |
|---|---|
| The mistakes you repeat (hung pieces, missed forks, missed mates…) in your recent games | The theme of the week and unit priorities; *shaky* units get refreshers |
| Where your games turn (opening / middlegame / endgame) | Which track gets more attention |
| Openings that lose points, and where you leave your prep | Opening units and the "left your line" notes |
| Test and retention results | Next steps, test-outs, extra review |
| Your pace, memory and fatigue | Set sizes and session length |
| Results against Dron | The bot's strength |
| Your event date and format | Event mode and test time limits |

## 16. A good week (example)

**Monday (Learn)**
1. Open Home and press **Start session**.
2. Warm-up and reviews.
3. Learn and Guided for the theme of the week.
4. Calculation.

**Tuesday (Practise):** Drill and Mix.

**Wednesday (Openings):**
1. The Italian lessons.
2. Play the lines (they're added to your repertoire).
3. The line trainer.

**Thursday (Endgame & strategy):** an endgame lesson, or a middlegame unit with a model game.

**Friday (Apply & test):** the unit test, then a game against Dron with the clock on and the safety check on.
Fix your mistakes afterwards.

**Weekend:**
- the Dron Round;
- a tournament if you have time;
- once a month, the skills check.

## 17. Troubleshooting

| Problem | Fix |
|---|---|
| "Dron is studying your games" won't go away | Analysis is still running; the page shows the time left. Leave Dron open |
| The AI coach says *built-in explainer* | Ollama isn't running, or the model isn't installed: `ollama pull qwen2.5:3b`. Everything else works without it |
| No puzzles | Import the puzzle database (see README) |
| "Stockfish not found" | Install Stockfish, or set `STOCKFISH_PATH` |
| A session step is stuck | **Skip** moves on; **Exit** returns Home with your progress kept |

## 18. Glossary

| Term | Meaning |
|---|---|
| **Loose piece** | Attacked and undefended, or attacked by a cheaper piece |
| **Unit** | One topic in the course, with its own path |
| **Theme of the week** | The unit your week is built around |
| **Gap** | An earlier-level unit your games say you still need |
| **Shaky** | Mastered, but coming back in your games |
| **Second weapon** | An alternative opening trained apart from your main repertoire |
| **Sparring** | A game against Dron from a chosen position |
| **Event mode** | The 14 days before your tournament |
| **Dron Round** | The weekly contest |
| **FSRS** | The spaced-repetition method behind your review queue |
