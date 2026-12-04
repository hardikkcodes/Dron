import Loader from "../components/Loader";
import { useEffect, useMemo, useState } from "react";
import type { Config } from "chessground/config";
import type { DrawShape } from "chessground/draw";
import Board from "../Board";
import CoachSays from "../components/CoachSays";
import EvalBar from "../components/EvalBar";
import EvalGraph from "../components/EvalGraph";
import {
  formatCp,
  getGame,
  getGameMistakes,
  gameSummary,
  getOpeningCheck,
  gameCourseLinks,
  markGameReviewed,
  winShare,
  type GameDetail,
  type MoveRow,
  type OpeningCheck,
} from "../api";
import { moveLabel, uciArrow, uciSquares } from "../chess-utils";

interface Props {
  gameId: string;
  onBack: () => void;
  onTrain: (theme: string) => void;
  onFix: (gameId: string) => void;
  onExploreLine: (moves: string[]) => void;
  onOpenUnit?: (unitId: string) => void;
}

const SYMBOL: Record<string, string> = { inaccuracy: "?!", mistake: "?", blunder: "??" };
const THEME_LABEL: Record<string, string> = {
  mate: "Checkmate",
  hangingPiece: "Hanging piece",
  fork: "Fork",
  advantage: "Win an advantage",
  kingsideAttack: "Kingside attack",
};

export default function GameReview({ gameId, onBack, onTrain, onFix, onExploreLine, onOpenUnit }: Props) {
  const [game, setGame] = useState<GameDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ply, setPly] = useState(0);
  const [showBest, setShowBest] = useState(true);
  const [fixCount, setFixCount] = useState(0);
  const [prep, setPrep] = useState<OpeningCheck | null>(null);
  const [summary, setSummary] = useState<{ text: string; source: string } | null>(null);

  useEffect(() => {
    getGame(gameId)
      .then((g) => {
        setGame(g);
        if (g.analysis) {
          markGameReviewed(gameId).catch(() => {});
          gameSummary(gameId).then(setSummary).catch(() => {});
        }
      })
      .catch((e) => setError(String(e.message ?? e)));
    getGameMistakes(gameId).then((m) => setFixCount(m.length)).catch(() => {});
    getOpeningCheck(gameId).then(setPrep).catch(() => {});
  }, [gameId]);

  const report = game?.analysis;
  const moves = report?.moves ?? [];
  const n = moves.length;

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement) return;
      if (e.key === "ArrowLeft") setPly((p) => Math.max(0, p - 1));
      if (e.key === "ArrowRight") setPly((p) => Math.min(n, p + 1));
      if (e.key === "Home") setPly(0);
      if (e.key === "End") setPly(n);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [n]);

  const current: MoveRow | undefined = ply > 0 ? moves[ply - 1] : undefined;
  const next: MoveRow | undefined = moves[ply]; // the move played from this position
  const fen = current ? current.fen_after : (report?.start_fen ?? "start");
  const cp = current ? current.cp_after : 0;

  const config: Config = useMemo(
    () => ({
      fen,
      orientation: report?.user_color ?? "white",
      viewOnly: true,
      lastMove: current ? uciSquares(current.uci) : undefined,
      highlight: { lastMove: true, check: true },
    }),
    [fen, report?.user_color, current],
  );

  const shapes: DrawShape[] = useMemo(() => {
    if (!next) return [];
    const s: DrawShape[] = [];
    if (next.class && next.best_uci !== next.uci) s.push(...uciArrow(next.uci, "red"));
    if (showBest && next.best_uci) s.push(...uciArrow(next.best_uci, "green"));
    return s;
  }, [next, showBest]);

  if (error) return <main className="page"><div className="error">{error}</div></main>;
  if (!game || !report) return <Loader />;

  const you = report.user_color;
  const opp: "white" | "black" = you === "white" ? "black" : "white";
  const youName = you === "white" ? game.white : game.black;
  const oppName = you === "white" ? game.black : game.white;
  const critical = report.critical_plies.map((p) => moves[p - 1]);

  const pairs: [MoveRow, MoveRow | undefined][] = [];
  for (let i = 0; i < moves.length; i += 2) pairs.push([moves[i], moves[i + 1]]);

  return (
    <>
    {onOpenUnit && <CourseLinks gameId={gameId} onOpenUnit={onOpenUnit} />}
    <main className="layout">
      <div>
        <div className="board-wrap">
          <EvalBar share={winShare(cp)} orientation={you} label={formatCp(cp)} />
          <Board config={config} shapes={shapes} />
        </div>
        <div className="controls center">
          <button onClick={() => setPly(0)}>⏮</button>
          <button onClick={() => setPly((p) => Math.max(0, p - 1))}>◀</button>
          <span className="muted ply">{current ? moveLabel(current.ply, current.san) : "Start"}</span>
          <button onClick={() => setPly((p) => Math.min(n, p + 1))}>▶</button>
          <button onClick={() => setPly(n)}>⏭</button>
          <label className="muted small toggle">
            <input type="checkbox" checked={showBest} onChange={(e) => setShowBest(e.target.checked)} /> best move
          </label>
        </div>
        <EvalGraph moves={moves} userColor={you} ply={ply} onSelect={setPly} />
      </div>

      <aside className="panel review">
        <button className="link" onClick={onBack}>← All games</button>
        <div className="players">
          <div>
            <b>{youName}</b> <span className="muted">(you, {you})</span>
          </div>
          <div className={`res ${game.user_result}`}>{game.result}</div>
          <div>
            {oppName} <span className="muted">({opp})</span>
          </div>
        </div>
        <div className="muted small">
          {game.opening ?? game.eco} · {game.speed}
          {game.time_control !== "-" && ` ${game.time_control}`}
          {game.url && (
            <>
              {" · "}
              <a href={game.url} target="_blank" rel="noreferrer">original</a>
            </>
          )}
        </div>

        <div className="acc-grid">
          {[you, opp].map((c) => {
            const s = report[c];
            return (
              <div key={c} className="acc">
                <div className="big">{s.accuracy ?? "—"}%</div>
                <div className="muted small">{c === you ? "Your accuracy" : "Opponent"}</div>
                <div className="small">
                  <span className="c-inaccuracy">{s.inaccuracy} ?!</span> · <span className="c-mistake">{s.mistake} ?</span> ·{" "}
                  <span className="c-blunder">{s.blunder} ??</span>
                </div>
              </div>
            );
          })}
        </div>

        <h3>By phase</h3>
        <div className="phases">
          {(["opening", "middlegame", "endgame"] as const).map((ph) => {
            const p = report.phases[ph];
            return (
              <div key={ph} className="phase">
                <span className="phase-name">{ph}</span>
                {p ? (
                  <>
                    <div className="bar"><div style={{ width: `${p.accuracy}%` }} /></div>
                    <span className="small">{p.accuracy}%</span>
                  </>
                ) : (
                  <span className="muted small">not reached</span>
                )}
              </div>
            );
          })}
        </div>

        {fixCount > 0 && (
          <div className="card fix-card">
            <div>
              <b>{fixCount} position{fixCount !== 1 ? "s" : ""}</b> from this game where you can find a better move.
            </div>
            <button className="primary" onClick={() => onFix(gameId)}>Fix your mistakes →</button>
          </div>
        )}

        {prep?.has_repertoire && prep.message && (
          <div className="card small">
            📚 {prep.message}
            {prep.event === "opponent_deviated" && prep.moves && (
              <div style={{ marginTop: 6 }}>
                <button className="link" onClick={() => onExploreLine(prep.moves!)}>Prepare a reply in Explore →</button>
              </div>
            )}
            {prep.ply && prep.event !== "followed" && (
              <div>
                <button className="link small" onClick={() => setPly(prep.ply! - 1)}>Show position</button>
              </div>
            )}
          </div>
        )}

        <CoachSays text={summary?.text ?? report.lessons.join(" ")} ai={summary?.source === "ai"} title="Coach's take" />
        {report.train_themes.length > 0 && (
          <div className="chips">
            {report.train_themes.map((t) => (
              <button key={t} className="chip primary" onClick={() => onTrain(t)}>
                Train: {THEME_LABEL[t] ?? t}
              </button>
            ))}
          </div>
        )}

        {critical.length > 0 && (
          <>
            <h3>Critical moments</h3>
            <ul className="critical">
              {critical.map((m) => (
                <li key={m.ply} onClick={() => setPly(m.ply - 1)} className={ply === m.ply - 1 ? "active" : ""}>
                  <span className={`c-${m.class}`}>{moveLabel(m.ply, m.san)}{SYMBOL[m.class!]}</span>
                  <span className="muted small"> best was <b>{m.best_san}</b> · −{m.drop.toFixed(0)}% win chance · {m.phase}</span>
                </li>
              ))}
            </ul>
          </>
        )}

        {next?.class && next.color === you && (
          <div className="card small">
            You played <b className={`c-${next.class}`}>{next.san}{SYMBOL[next.class]}</b> (red). Better:{" "}
            <b>{next.best_san}</b> (green)
            <div className="muted">{next.best_pv}</div>
          </div>
        )}

        <h3>Moves</h3>
        <div className="movelist">
          {pairs.map(([w, b], i) => (
            <div key={i} className="mrow">
              <span className="mnum">{i + 1}.</span>
              {[w, b].map((m) =>
                m ? (
                  <span
                    key={m.ply}
                    className={`mv ${m.class ? `c-${m.class}` : ""} ${ply === m.ply ? "active" : ""}`}
                    onClick={() => setPly(m.ply)}
                  >
                    {m.san}
                    {m.class ? SYMBOL[m.class] : ""}
                  </span>
                ) : (
                  <span key="empty" />
                ),
              )}
            </div>
          ))}
        </div>
      </aside>
    </main>
    </>
  );
}

/** "Back to the course": what this game's mistakes mean for your units. */
function CourseLinks({ gameId, onOpenUnit }: { gameId: string; onOpenUnit: (id: string) => void }) {
  const [links, setLinks] = useState<{ motif: string; label: string; unit_id: string; unit: string }[]>([]);
  useEffect(() => {
    gameCourseLinks(gameId).then((r) => setLinks(r.links)).catch(() => setLinks([]));
  }, [gameId]);
  if (!links.length) return null;
  return (
    <section className="card titled" style={{ marginBottom: 12 }}>
      <div className="box-title"><span>Back to the course</span></div>
      <ul className="link-list">
        {links.map((l) => (
          <li key={l.motif}>
            {l.label} in this game → <button className="link" onClick={() => onOpenUnit(l.unit_id)}>{l.unit}</button>
          </li>
        ))}
      </ul>
    </section>
  );
}
