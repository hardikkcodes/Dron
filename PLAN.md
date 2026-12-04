# Chess Trainer — Project Plan

A personal, **100% free**, local-first chess coach that learns how *you* play and trains you
across openings, middlegames, endgames and tactics — with a simple interface.

---

## 1. Principles

1. **Completely free.** No paid APIs, ever. Engine, data, and the LLM all run locally or use free public data.
2. **Engine calculates, LLM explains.** Stockfish / tablebases decide what's true; the local LLM only turns those facts into plain language. It never invents moves.
3. **One player model drives everything.** Every puzzle, drill, game and lesson updates a single profile of you, and that profile decides what you see next.
4. **Simple interface.** Opening the app answers one question: *"What should I work on today?"* Depth is one click away, never in your face.
5. **Local-first.** Runs on your PC (localhost). Your data stays with you.

---

## 2. Tech stack (all free)

| Layer | Choice |
|---|---|
| Frontend | React + TypeScript (Vite), **chessground** board, **chess.js** rules |
| Backend | Python + **FastAPI**, **python-chess**, **SQLite** |
| Engine | **Stockfish** (native, backend) + Stockfish WASM (live eval in browser) |
| Human-like opponent | **Maia** (via lc0) — plays like a human at a chosen rating |
| Local LLM | **Ollama** running a small open model (e.g. Qwen / Llama / Gemma 7–14B, quantized) on your RTX 3060 |
| ML | scikit-learn / LightGBM (small, fast, trained only on your data) |
| Spaced repetition | **FSRS** algorithm (open source) |

**Free data sources**
- Lichess puzzle database — millions of rated, theme-tagged puzzles (CC0)
- `lichess-org/chess-openings` — every named opening/variation (CC0)
- Lichess Opening Explorer API — master + amateur move statistics
- Lichess masters PGN / free master-game collections — model games per opening & structure
- Syzygy tablebases (Lichess tablebase API) — perfect endgame play ≤7 pieces
- Lichess & Chess.com public APIs — automatic import of your games

**Your machine:** Ryzen 5 8500G, 31 GB RAM, RTX 3060 — comfortably runs Stockfish + a 7–14B local LLM.

---

## 3. The coaching loop

```
 Play / import games ─► Analyze ─► Update player model ─► Choose training ─► Record results ─┐
          ▲                                                                                   │
          └───────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Modules

### A. Game analysis (after every game)
- Auto-import from Lichess/Chess.com, or play inside the app (vs Stockfish or Maia).
- Per-move eval; blunder / mistake / inaccuracy by **win-probability drop**; accuracy %.
- Phase split (opening / middlegame / endgame) with per-phase scores.
- **Critical moments**: where the game turned, which motif you missed, where you left your repertoire.
- **"Where to build from"**: for each game, the 2–3 positions with the most learning value, each with:
  the plan the engine prefers, the pawn structure, and a link to the matching lesson/drill.
- Coach summary (local LLM): 3 lessons in plain words + "train this next" buttons.

### B. Player model — the ML brain
Layered so it works from day one and gets smarter as data grows:

| Layer | What it does | When |
|---|---|---|
| **Skill ratings** | A rating per concept: each tactical theme, endgame type, opening line, pawn structure, game phase, time management (Glicko-style, updated every attempt) | Day 1 |
| **Memory model** | FSRS tracks how well you *remember* each opening move, endgame technique, failed puzzle → schedules reviews before you forget | Day 1 |
| **Success predictor** | Model trained on *your* attempts: P(you solve this) from features like theme, difficulty, phase, opening, time of day, recent streak. Used to keep training in the sweet spot (~70–80% success) | After ~300 attempts |
| **Content chooser** | Contextual bandit: balances *weakness* (train what's weak), *growth* (what improves fastest for you), and *enjoyment* (what you skip vs. finish) | After ~1–2 weeks of use |
| **Style profile** | From your games: open vs closed preference, tactical vs positional, risk taking, piece preferences → recommends openings & structures that suit you | After ~30 games |
| **Similar-position finder** | Position embeddings: "you struggle in positions like this" → pulls matching puzzles & master games | Later |

Every recommendation shows a one-line **"why"** (e.g. *"Knight forks: your weakest theme, missed twice this week"*).

### C. Puzzles
- Adaptive selection from the Lichess DB, driven by the player model.
- Prefers puzzles arising from **your openings**.
- **Your mistakes → your puzzles**: every blunder in your games becomes a puzzle.
- Failed puzzles return on an FSRS schedule.
- Modes: daily set, theme focus, timed rush, "blind spots" (your 5 weakest themes).

### D. Openings — learn every variation
- **Opening explorer tree**: browse every named variation, with master/amateur stats at each move.
- **Learn mode**: walk a line move by move with the *idea* behind each move (structure, plans, typical traps) — explanation built from engine + stats + LLM.
- **Model games**: master games for each variation, to see the plans played out.
- **Repertoire builder**: choose your lines as White and Black (style profile suggests fits).
- **Drill mode**: Chessable-style move recall with FSRS.
- **Sparring**: start from the end of your line and play it out vs Maia at your level.
- **Game feedback**: shows where you left book in real games and what it cost.

### E. Middlegames — plans & positions
- **Pawn-structure library**: IQP, hanging pawns, Carlsbad, Maroczy, Hedgehog, French/Caro chains, King's Indian, etc. — each with typical plans, piece placement, pawn breaks, model games.
- **Structure classifier**: automatically tags positions in your games, so lessons link to *your* positions.
- **Guess the move**: play through master games, scored against engine & master choice.
- **Plan trainer**: "what's the plan here?" — choose between candidate plans, then see the engine/master verdict.
- **Play from position**: take any critical position (yours or a master's) and play it out vs Maia/Stockfish.

### F. Endgames
- **Curriculum**: K+P basics → opposition → Lucena / Philidor / Vancura → R vs P → minor-piece endings → Q endings.
- **Tablebase sparring**: play vs perfect defense; instant feedback when a move throws away the win/draw.
- **Conversion trainer**: winning positions from your own games — convert them.
- FSRS reviews for each technique.

### G. Home dashboard (the simple interface)
- **Today's plan** (~20–40 min, adjustable): e.g. *10 puzzles (forks) · Caro-Kann review · 1 rook endgame · analyze yesterday's game*.
- **Skill map**: radar / heatmap of strengths and weaknesses.
- **Progress over time** per skill.
- Everything else lives under 5 tabs: **Play · Analyze · Puzzles · Openings · Learn** (middlegame + endgame).

---

## 5. Roadmap

| Phase | Deliverable |
|---|---|
| **0. Setup** | Install Node, Git, Stockfish, Ollama; project skeleton; board renders; Stockfish evaluates a position |
| **1. MVP** | Import your games → analysis report with critical moments; puzzles from Lichess DB with per-theme ratings |
| **2. Player model v1** | Skill ratings + FSRS; adaptive puzzle choice; mistakes → puzzles; dashboard with today's plan |
| **3. Openings** | Variation explorer, learn mode, repertoire builder, drills, sparring vs Maia |
| **4. Endgames** | Curriculum + tablebase sparring + conversion trainer |
| **5. Local LLM coach** | Ollama integration: game summaries, move/plan explanations, "why this training" |
| **6. Middlegames** | Structure library + classifier, guess-the-move, plan trainer |
| **7. Curriculum** | A real chess school: levels → weekly units → daily rhythm, learn/practise/apply/test/revisit, competition prep — see [docs/CURRICULUM.md](docs/CURRICULUM.md) (supersedes the old 6/7 below) |
| *(old 6) Middlegames* | Folded into the Curriculum's Strategy track (Phase 7f) |
| *(old 7) Player model v2* | Success predictor, content bandit, style profile, similar-position finder — after the Curriculum |

Each phase ends with something usable on its own.

---

## 6. Risks & mitigations

- **Small local LLMs hallucinate chess** → they only receive engine-verified facts (best line, eval, motif tags, structure) and are asked to explain, never to calculate.
- **Analysis is slow at depth** → background job queue; quick pass first, deep pass later.
- **Puzzle DB is large** → one-time import into indexed SQLite.
- **ML needs data** → start with transparent statistics; switch on learned models only after enough attempts.
- **Licensing** → chessground/Stockfish are GPL: fine for personal use; matters only if ever sold.

---

## 7. Open questions
- Approx. rating, and Lichess / Chess.com usernames (for import + starting difficulty).
- Your coding involvement: build-and-explain, or you write parts yourself?
