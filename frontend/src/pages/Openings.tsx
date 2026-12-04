import Loader from "../components/Loader";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Chess, type Square } from "chess.js";
import type { Config } from "chessground/config";
import type { DrawShape } from "chessground/draw";
import Board, { type Key } from "../Board";
import {
  addRepertoireLine,
  analyze,
  answerReview,
  deleteRepertoireMove,
  explore,
  formatScore,
  getMyOpenings,
  getRepertoire,
  nextDrill,
  type DrillItem,
  type Explore as ExploreData,
  type EngineLine,
  type MyOpening,
  type RepMove,
  type Repertoire,
} from "../api";
import { legalDests, turnColor, uciArrow, uciSquares } from "../chess-utils";
import { usePuzzleSolver, type PuzzleSpec } from "../usePuzzleSolver";

type Tab = "explore" | "repertoire" | "drill" | "mine";
type Side = "white" | "black";

interface Props {
  tab: Tab;
  onTab: (t: Tab) => void;
  line: string[];
  onLine: (moves: string[]) => void;
  onPlayFrom: (moves: string[]) => void;
  onSwitchLearn: () => void;
}

export default function Openings({ tab, onTab, line, onLine, onPlayFrom, onSwitchLearn }: Props) {
  return (
    <main className="page">
      <div className="seg mobile-only" style={{ alignSelf: "flex-start" }}>
        <button className="on">Openings</button>
        <button onClick={onSwitchLearn}>Endgames</button>
      </div>
      <div className="page-head" style={{ marginBottom: 0 }}>
        <div>
          <h1>Openings</h1>
          <p>Explore every variation, build your repertoire, and drill it until it's automatic.</p>
        </div>
      </div>
      <div className="seg subtabs" style={{ alignSelf: "flex-start" }}>
        {(
          [
            ["explore", "Explore"],
            ["repertoire", "My repertoire"],
            ["drill", "Drill"],
            ["mine", "My openings"],
          ] as [Tab, string][]
        ).map(([k, label]) => (
          <button key={k} className={tab === k ? "on" : ""} onClick={() => onTab(k)}>
            {label}
          </button>
        ))}
      </div>
      {tab === "explore" && <ExploreView line={line} onLine={onLine} onPlayFrom={onPlayFrom} />}
      {tab === "repertoire" && <RepertoireView onOpen={(m) => { onLine(m); onTab("explore"); }} onDrill={() => onTab("drill")} />}
      {tab === "drill" && <DrillView />}
      {tab === "mine" && <MineView />}
    </main>
  );
}

// ------------------------------------------------------------------ explore

function sansOf(moves: string[]): string[] {
  const g = new Chess();
  return moves.map((u) => g.move({ from: u.slice(0, 2) as Square, to: u.slice(2, 4) as Square, promotion: (u[4] as "q") ?? undefined }).san);
}

function WdlBar({ w, d, b }: { w: number; d: number; b: number }) {
  const t = w + d + b || 1;
  const pct = (x: number) => `${Math.round((x / t) * 100)}%`;
  return (
    <div className="wdl" title={`White ${pct(w)} · Draw ${pct(d)} · Black ${pct(b)}`}>
      <span className="w" style={{ width: pct(w) }}>{w / t > 0.15 ? pct(w) : ""}</span>
      <span className="d" style={{ width: pct(d) }}>{d / t > 0.15 ? pct(d) : ""}</span>
      <span className="b" style={{ width: pct(b) }}>{b / t > 0.15 ? pct(b) : ""}</span>
    </div>
  );
}

function fmtCount(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${Math.round(n / 1_000)}k`;
  return String(n);
}

export function ExploreView({ line, onLine, onPlayFrom, build }: {
  line: string[];
  onLine: (m: string[]) => void;
  onPlayFrom: (m: string[]) => void;
  /** Guided-session step: build a line for this color, then hand back. */
  build?: { color: Side; onDone: () => void };
}) {
  const [added, setAdded] = useState(false);
  const [source, setSource] = useState<"masters" | "lichess">("masters");
  const [data, setData] = useState<ExploreData | null>(null);
  const [evalLine, setEvalLine] = useState<EngineLine | null>(null);
  const [orientation, setOrientation] = useState<Side>("white");
  const [msg, setMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const fen = useMemo(() => {
    const g = new Chess();
    for (const u of line) g.move({ from: u.slice(0, 2) as Square, to: u.slice(2, 4) as Square, promotion: (u[4] as "q") ?? undefined });
    return g.fen();
  }, [line]);
  const game = useMemo(() => new Chess(fen), [fen]);
  const sans = useMemo(() => sansOf(line), [line]);

  const load = useCallback(() => {
    setLoading(true);
    explore(line, source)
      .then(setData)
      .catch((e) => setMsg(String(e.message ?? e)))
      .finally(() => setLoading(false));
  }, [line, source]);
  useEffect(load, [load]);

  useEffect(() => {
    const ctrl = new AbortController();
    setEvalLine(null);
    analyze(fen, 16, 1, ctrl.signal).then((a) => setEvalLine(a.lines[0] ?? null)).catch(() => {});
    return () => ctrl.abort();
  }, [fen]);

  const onMove = (from: Key, to: Key) => {
    const piece = game.get(from as Square);
    const promo = piece?.type === "p" && (to[1] === "8" || to[1] === "1") ? "q" : "";
    onLine([...line, `${from}${to}${promo}`]);
    setMsg(null);
  };

  const config: Config = useMemo(
    () => ({
      fen,
      orientation,
      turnColor: turnColor(game),
      lastMove: line.length ? uciSquares(line[line.length - 1]) : undefined,
      check: game.inCheck(),
      movable: { free: false, color: turnColor(game), dests: legalDests(game), showDests: true, events: { after: onMove } },
      highlight: { lastMove: true, check: true },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [fen, orientation],
  );

  const shapes: DrawShape[] = useMemo(() => {
    if (!data || data.fen !== fen) return [];
    const s: DrawShape[] = [];
    data.candidates.slice(0, 3).forEach((c, i) => {
      if (c.db) s.push(...uciArrow(c.uci, i === 0 ? "blue" : "paleBlue"));
    });
    data.candidates.filter((c) => c.rep.some((r) => r.is_user)).forEach((c) => s.push(...uciArrow(c.uci, "green")));
    return s;
  }, [data, fen]);

  const addToRep = async (color: Side) => {
    try {
      const r = await addRepertoireLine(color, line);
      if (r.added) setAdded(true);
      setMsg(
        `Added ${r.added} move${r.added !== 1 ? "s" : ""} to your ${color} repertoire.` +
          (r.replaced.length ? ` Replaced your previous choice (${r.replaced.join(", ")}).` : "") +
          (r.added ? " Your moves will show up in Drill." : ""),
      );
      load();
    } catch (e) {
      setMsg(String((e as Error).message ?? e));
    }
  };

  return (
    <div className="layout">
      <div>
        <div className="board-wrap">
          <Board config={config} shapes={shapes} />
        </div>
        <div className="controls center">
          <button onClick={() => onLine([])} disabled={!line.length}>⏮</button>
          <button onClick={() => onLine(line.slice(0, -1))} disabled={!line.length}>◀</button>
          <button onClick={() => setOrientation((o) => (o === "white" ? "black" : "white"))}>Flip</button>
          {evalLine && <span className="muted small">Engine: <b>{formatScore(evalLine)}</b> ({evalLine.move_san})</span>}
        </div>
      </div>

      <aside className="panel">
        {build && (
          <div className="reason" style={{ marginTop: 0, marginBottom: 12 }}>
            <b>Build your {build.color} repertoire.</b> Play the moves you want on the board (both sides) —
            the table shows how often masters play each move. When you like the line, click
            “+ {build.color === "white" ? "White" : "Black"} repertoire”.
            {added && (
              <div style={{ marginTop: 8 }}>
                <button className="primary" onClick={build.onDone}>Line added · continue session →</button>
              </div>
            )}
          </div>
        )}
        <div className="opening-name">
          {data?.opening ? (
            <>
              <span className="muted">{data.opening.eco}</span> {data.opening.name}
            </>
          ) : (
            <span className="muted">Starting position</span>
          )}
        </div>
        <div className="breadcrumb">
          {sans.map((s, i) => (
            <button key={i} className="crumb" onClick={() => onLine(line.slice(0, i + 1))}>
              {i % 2 === 0 ? `${i / 2 + 1}.` : ""}
              {s}
            </button>
          ))}
        </div>

        <div className="row" style={{ marginTop: 10 }}>
          <div className="seg small-seg">
            <button className={source === "masters" ? "on" : ""} onClick={() => setSource("masters")}>Masters</button>
            <button className={source === "lichess" ? "on" : ""} onClick={() => setSource("lichess")}>
              Players at your level
            </button>
          </div>
          {loading && <span className="muted small">loading…</span>}
        </div>
        {data && !data.explorer_available && (
          <div className="muted small">Online stats unavailable right now — showing names, your games and repertoire.</div>
        )}

        <table className="explorer">
          <thead>
            <tr>
              <th>Move</th>
              <th>Games</th>
              <th style={{ width: "40%" }}>White · Draw · Black</th>
              <th>You</th>
            </tr>
          </thead>
          <tbody>
            {data?.candidates.slice(0, 14).map((c) => (
              <tr key={c.uci} onClick={() => onLine([...line, c.uci])}>
                <td>
                  <b>{c.san}</b>
                  {c.rep.some((r) => r.is_user) && <span className="rep-mark" title="In your repertoire"> ★</span>}
                  {c.rep.some((r) => !r.is_user) && <span className="rep-mark opp" title="Prepared for this reply"> ✓</span>}
                  {c.lines[0] && <div className="muted tiny">{c.lines[0].name.replace(/^[^:]+: ?/, "") || c.lines[0].name}</div>}
                </td>
                <td className="muted">{c.db ? fmtCount(c.db.games) : "—"}</td>
                <td>{c.db ? <WdlBar w={c.db.white} d={c.db.draws} b={c.db.black} /> : null}</td>
                <td className="small">
                  {c.yours ? (
                    <span title={`${c.yours.wins}W ${c.yours.draws}D ${c.yours.losses}L`}>
                      {c.yours.games} · {c.yours.score}%
                    </span>
                  ) : (
                    ""
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {data && data.candidates.length === 0 && <div className="muted small">No data for this position.</div>}

        <h3>Use this line</h3>
        <div className="controls" style={{ marginTop: 0 }}>
          <button onClick={() => addToRep("white")} disabled={!line.length}>+ White repertoire</button>
          <button onClick={() => addToRep("black")} disabled={line.length < 2}>+ Black repertoire</button>
          <button className="primary" onClick={() => onPlayFrom(line)}>Play from here vs bot</button>
        </div>
        {msg && <div className="muted small" style={{ marginTop: 8 }}>{msg}</div>}
        <div className="muted tiny" style={{ marginTop: 10 }}>
          Arrows: blue = most played, green = your repertoire. ★ your move · ✓ reply you've prepared. "You" = your own games from this position.
        </div>
      </aside>
    </div>
  );
}

// --------------------------------------------------------------- repertoire

function RepertoireView({ onOpen, onDrill }: { onOpen: (moves: string[]) => void; onDrill: () => void }) {
  const [color, setColor] = useState<Side>("white");
  const [rep, setRep] = useState<Repertoire | null>(null);

  const load = useCallback(() => {
    getRepertoire(color).then(setRep).catch(() => {});
  }, [color]);
  useEffect(load, [load]);

  const children = useMemo(() => {
    const m = new Map<string, RepMove[]>();
    for (const r of rep?.moves ?? []) {
      const list = m.get(r.line) ?? [];
      list.push(r);
      m.set(r.line, list);
    }
    return m;
  }, [rep]);

  const remove = async (r: RepMove) => {
    if (!window.confirm(`Remove ${r.san} and everything after it?`)) return;
    await deleteRepertoireMove(r.id);
    load();
  };

  const render = (lineKey: string, depth: number): JSX.Element[] => {
    const kids = children.get(lineKey) ?? [];
    return kids.flatMap((r) => {
      const ply = lineKey ? lineKey.split(" ").length : 0;
      const label = ply % 2 === 0 ? `${ply / 2 + 1}. ${r.san}` : `${Math.floor(ply / 2) + 1}… ${r.san}`;
      const full = (lineKey ? `${lineKey} ` : "") + r.uci;
      return [
        <div key={r.id} className={`rep-row ${r.is_user ? "mine" : ""}`} style={{ paddingLeft: depth * 14 }}>
          <button className="link" onClick={() => onOpen(full.split(" "))}>{label}</button>
          <button className="x" onClick={() => remove(r)} title="Remove this move and its continuations">✕</button>
        </div>,
        ...render(full, kids.length > 1 ? depth + 1 : depth),
      ];
    });
  };

  return (
    <div className="card">
      <div className="row">
        <div className="seg">
          <button className={color === "white" ? "on" : ""} onClick={() => setColor("white")}>♔ As White</button>
          <button className={color === "black" ? "on" : ""} onClick={() => setColor("black")}>♚ As Black</button>
        </div>
        {rep && (
          <span className="muted small">
            {rep.user_moves} of your moves · {rep.due} due
          </span>
        )}
        {rep && rep.due > 0 && <button className="primary" onClick={onDrill}>Drill now</button>}
      </div>
      {rep && rep.moves.length === 0 ? (
        <p className="muted">
          Empty. Go to <b>Explore</b>, play through a line you like, and click “+ {color === "white" ? "White" : "Black"} repertoire”.
          Add the opponent replies you want to be ready for, too — each of your moves becomes a drill card.
        </p>
      ) : (
        <div className="rep-tree">{render("", 0)}</div>
      )}
      <div className="muted tiny">Green = your moves (drilled). Grey = opponent moves you've prepared for. Click a move to open it in Explore.</div>
    </div>
  );
}

// -------------------------------------------------------------------- drill

export function DrillView({ limit, onStepDone }: { limit?: number; onStepDone?: () => void } = {}) {
  const [color, setColor] = useState<Side | null>(null);
  const [item, setItem] = useState<DrillItem | null>(null);
  const [none, setNone] = useState(false);
  const [practice, setPractice] = useState(false);
  const [count, setCount] = useState(0);
  const [nonce, setNonce] = useState(0);
  const [scheduled, setScheduled] = useState<string | null>(null);

  const load = useCallback(
    (exclude?: number) => {
      setScheduled(null);
      nextDrill(color, exclude, practice)
        .then((it) => {
          setItem(it);
          setNonce((n) => n + 1);
          setNone(false);
        })
        .catch(() => {
          setItem(null);
          setNone(true);
        });
    },
    [color, practice],
  );
  useEffect(() => load(), [load]);

  const spec: PuzzleSpec | null = useMemo(
    () => (item ? { key: `${item.item_id}:${nonce}`, fen: item.fen, solution: [item.uci], opponentFirst: false } : null),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [item, nonce],
  );
  const solver = usePuzzleSolver(spec, {
    onComplete: (ok, t) => {
      if (!item) return;
      setCount((c) => c + 1);
      if (!practice) {
        answerReview(item.item_id, ok, t).then((r) =>
          setScheduled(r.next_in_days < 0.05 ? "Comes back in a few minutes." : `Next drill in ${Math.max(1, Math.round(r.next_in_days))} day(s).`),
        );
      }
    },
  });
  const done = solver.phase === "solved" || solver.phase === "failed";
  const lastMove = item?.line.length ? uciSquares(item.line[item.line.length - 1]) : undefined;
  const config = useMemo(() => ({ ...solver.config, lastMove: solver.config.lastMove ?? lastMove }), [solver.config, lastMove]);

  const filter = (
    <div className="seg small-seg">
      {([null, "white", "black"] as (Side | null)[]).map((c) => (
        <button key={String(c)} className={color === c ? "on" : ""} onClick={() => setColor(c)}>
          {c === null ? "Both" : c === "white" ? "White" : "Black"}
        </button>
      ))}
    </div>
  );

  if (none) {
    return (
      <section className="card center-card">
        <div className="big">📚</div>
        <h2>{practice ? "Your repertoire is empty" : "No opening moves due"}</h2>
        <p className="muted">
          {practice
            ? "Add lines from Explore first."
            : "Everything is fresh in memory. Come back later — or practice anyway (doesn't change the schedule)."}
        </p>
        <div className="controls center">
          {filter}
          {onStepDone ? (
            <button className="primary" onClick={onStepDone}>Continue session →</button>
          ) : (
            !practice && <button className="primary" onClick={() => setPractice(true)}>Practice anyway</button>
          )}
        </div>
      </section>
    );
  }
  if (!item) return <Loader />;

  return (
    <div className="layout">
      <div className="board-wrap">
        <Board config={config} shapes={solver.shapes} />
      </div>
      <aside className="panel">
        <div className="row">
          {filter}
          <span className="muted small">{practice ? "Practice mode" : `${item.remaining} due`}{count > 0 && ` · ${count} done`}</span>
        </div>
        <h2>{item.opening?.name ?? "Your repertoire"}</h2>
        <div className="muted small">
          {item.line_san.length
            ? item.line_san.map((s, i) => (i % 2 === 0 ? `${i / 2 + 1}.${s}` : s)).join(" ")
            : "Starting position"}
        </div>
        <div className="status">
          {solver.phase === "solving" && `Your move as ${item.color}?`}
          {solver.phase === "solved" && "Correct! ✅"}
          {solver.phase === "failed" && `Your repertoire move is ${item.san}.`}
        </div>
        {solver.feedback && solver.phase === "solving" && (
          <div className={`feedback ${solver.failed ? "bad" : ""}`}>{solver.feedback}</div>
        )}
        <div className="controls">
          {solver.phase === "solving" && (
            <>
              <button onClick={solver.showHint}>Hint</button>
              <button onClick={solver.showSolution}>Show move</button>
            </>
          )}
          {done && (onStepDone && limit !== undefined && count >= limit ? (
            <button className="primary" onClick={onStepDone}>Continue session →</button>
          ) : (
            <button className="primary" onClick={() => load(item.item_id)}>Next →</button>
          ))}
        </div>
        {scheduled && <div className="muted small">{scheduled}</div>}
      </aside>
    </div>
  );
}

// --------------------------------------------------------------- my openings

function MineView() {
  const [rows, setRows] = useState<MyOpening[] | null>(null);
  useEffect(() => {
    getMyOpenings().then(setRows).catch(() => setRows([]));
  }, []);
  if (!rows) return <Loader />;
  if (!rows.length) return <p className="muted">Import or play some games to see how your openings perform.</p>;
  return (
    <div className="card">
      <table className="games">
        <thead>
          <tr>
            <th>Opening</th>
            <th>As</th>
            <th>Games</th>
            <th>W / D / L</th>
            <th style={{ width: "25%" }}>Score</th>
            <th>Accuracy</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={`${r.color}:${r.name}`}>
              <td>{r.name}</td>
              <td><span className={`dot ${r.color}`} />{r.color}</td>
              <td>{r.games}</td>
              <td className="small">
                <span className="res win">{r.wins}</span> / {r.draws} / <span className="res loss">{r.losses}</span>
              </td>
              <td>
                <div className="bar">
                  <div className={r.score < 45 ? "weak" : r.score > 60 ? "strong" : ""} style={{ width: `${r.score}%` }} />
                </div>
                <span className="small">{r.score}%</span>
              </td>
              <td>{r.accuracy ?? "—"}%</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="muted tiny" style={{ marginTop: 8 }}>
        Low score (orange) = an opening worth studying or replacing. Score = wins + ½ draws.
      </div>
    </div>
  );
}
