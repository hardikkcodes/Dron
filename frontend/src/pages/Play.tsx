import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Chess, type Square } from "chess.js";
import type { Config } from "chessground/config";
import Board, { type Key } from "../Board";
import {
  TIME_CONTROLS,
  flagPlay,
  getCurrentPlay,
  getPlay,
  getPlayInfo,
  getTimeUse,
  newPlay,
  playMove,
  resignPlay,
  safetyCheck,
  type PlayInfo,
  type PlayState,
  type TimeUse,
} from "../api";
import { legalDests, turnColor, uciSquares } from "../chess-utils";
import { playMoveSound, sounds } from "../sound";

const BOT_DELAY_MS = 1000;

function pref(key: string, fallback: string): string {
  try {
    return localStorage.getItem(key) ?? fallback;
  } catch {
    return fallback;
  }
}
function setPref(key: string, v: string): void {
  try {
    localStorage.setItem(key, v);
  } catch {
    /* ignore */
  }
}

function fmtClock(ms: number): string {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

/** Both clocks, ticking locally from the server's last snapshot. Calls onFlag when your time runs out. */
function Clocks({ game, onFlag }: { game: PlayState; onFlag: () => void }) {
  const c = game.clock!;
  const skew = useMemo(() => Date.now() / 1000 - c.server_now, [c.server_now]);
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    if (game.status !== "playing") return;
    const id = window.setInterval(() => setNow(Date.now()), 200);
    return () => window.clearInterval(id);
  }, [game.status]);
  const whiteToMove = new Chess(game.fen).turn() === "w";
  const elapsed = game.status === "playing" ? Math.max(0, (now / 1000 - skew - c.turn_started) * 1000) : 0;
  const w = c.white_ms - (whiteToMove ? elapsed : 0);
  const b = c.black_ms - (!whiteToMove ? elapsed : 0);
  const mine = game.user_color === "white" ? w : b;
  const flagged = useRef(false);
  useEffect(() => {
    if (game.status === "playing" && mine <= 0 && !flagged.current) {
      flagged.current = true;
      onFlag();
    }
  }, [mine, game.status, onFlag]);
  const row = (label: string, ms: number, active: boolean) => (
    <div className={`play-clock ${active ? "active" : ""} ${ms < 20000 ? "low" : ""}`}>
      <span>{label}</span>
      <b>{fmtClock(ms)}</b>
    </div>
  );
  const youWhite = game.user_color === "white";
  return (
    <div className="play-clocks">
      {row(`🤖 Bot ${game.bot_rating}`, youWhite ? b : w, game.status === "playing" && whiteToMove !== youWhite)}
      {row("You", youWhite ? w : b, game.status === "playing" && whiteToMove === youWhite)}
    </div>
  );
}

/** Seconds per move after a timed game, coloured by mistakes, plus what it means. */
function TimeUseCard({ id, ready }: { id: number; ready: boolean }) {
  const [t, setT] = useState<TimeUse | null>(null);
  useEffect(() => {
    getTimeUse(id).then(setT).catch(() => {});
  }, [id, ready]);
  if (!t || !t.timed || !t.moves.length) return null;
  const max = Math.max(...t.moves.map((m) => m.seconds), 1);
  const W = 300;
  const bw = W / t.moves.length;
  return (
    <div className="card" style={{ marginTop: 10 }}>
      <div className="card-title">Time use ({t.tc})</div>
      <svg viewBox={`0 0 ${W} 70`} className="time-chart" preserveAspectRatio="none">
        {t.moves.map((m, i) => {
          const h = Math.max(2, (m.seconds / max) * 64);
          const cls = m.class === "blunder" ? "#cc0000" : m.class === "mistake" ? "#e07b00" : m.class === "inaccuracy" ? "#3b6fd8" : "#9aa7c7";
          return <rect key={m.ply} x={i * bw + 0.5} y={68 - h} width={Math.max(1, bw - 1)} height={h} fill={cls}><title>{`${m.san}: ${m.seconds}s`}</title></rect>;
        })}
      </svg>
      <div className="tiny muted">Each bar is one of your moves (taller = longer think). Red = blunder, orange = mistake, blue = inaccuracy.</div>
      <ul className="link-list small">{t.insights.map((x) => <li key={x}>{x}</li>)}</ul>
    </div>
  );
}

interface Props {
  /** Optional opening line to start from (from the Openings explorer). */
  startLine?: string[] | null;
  /** Colour to start with (e.g. sparring from your repertoire). */
  startColor?: "white" | "black";
  onClearStart?: () => void;
  onFix: (gameId: string) => void;
  onOpenGame: (gameId: string) => void;
  /** Guided-session mode: offer to continue once the game is over. */
  onStepDone?: () => void;
}

type Color = "white" | "black" | "random";

function resultText(s: PlayState): string {
  if (!s.result) return "";
  const youWhite = s.user_color === "white";
  const won = (s.result === "1-0") === youWhite && s.result !== "1/2-1/2";
  const reason = s.reason ?? "";
  if (s.result === "1/2-1/2") return `Draw · ${reason}`;
  return `${won ? "You won" : "You lost"} · ${reason}`;
}

/** Play the adaptive bot. Afterwards the game is analyzed and you fix your own mistakes. */
export default function Play({ startLine, startColor, onClearStart, onFix, onOpenGame, onStepDone }: Props) {
  const [info, setInfo] = useState<PlayInfo | null>(null);
  const [game, setGame] = useState<PlayState | null>(null);
  const [color, setColor] = useState<Color>(startColor ?? "random");
  const [auto, setAuto] = useState(true);
  const [custom, setCustom] = useState(1200);
  const [pending, setPending] = useState<string | null>(null); // your move, shown while the bot thinks
  const [error, setError] = useState<string | null>(null);
  const [ratingBefore, setRatingBefore] = useState<number | null>(null);
  const [confirmResign, setConfirmResign] = useState(false);
  const [tc, setTc] = useState<string>(pref("ct.tc", "untimed"));
  const [safety, setSafety] = useState(pref("ct.safety", "on") === "on");
  const [warn, setWarn] = useState<{ uci: string; warnings: string[] } | null>(null);
  const [version, setVersion] = useState(0);

  const refreshInfo = () => getPlayInfo().then((i) => {
    setInfo(i);
    setCustom((c) => (c === 1200 ? i.suggested_bot : c));
  }).catch(() => {});

  useEffect(() => {
    refreshInfo();
    getCurrentPlay().then(setGame).catch(() => {});
  }, []);

  // After the game: poll until analysis + mistake extraction are ready.
  useEffect(() => {
    if (!game || game.status !== "finished" || !game.game_id || game.analysis?.ready) return;
    const timer = window.setInterval(() => {
      getPlay(game.id).then((s) => {
        setGame(s);
        if (s.analysis?.ready) window.clearInterval(timer);
      });
    }, 2500);
    return () => window.clearInterval(timer);
  }, [game?.id, game?.status, game?.analysis?.ready]);

  const start = async () => {
    setError(null);
    try {
      const s = await newPlay(color, auto ? null : custom, startLine ?? [], tc === "untimed" ? null : tc);
      setRatingBefore(s.your_rating);
      setGame(s);
      setConfirmResign(false);
      onClearStart?.();
    } catch (e) {
      setError(String((e as Error).message ?? e));
    }
  };

  // Position shown: server position plus your pending move while the bot thinks.
  const fen = useMemo(() => {
    if (!game) return new Chess().fen();
    if (!pending) return game.fen;
    const g = new Chess(game.fen);
    try {
      g.move({ from: pending.slice(0, 2) as Square, to: pending.slice(2, 4) as Square, promotion: "q" });
    } catch {
      return game.fen;
    }
    return g.fen();
  }, [game, pending]);
  const board = useMemo(() => new Chess(fen), [fen]);

  const onFlag = useCallback(() => {
    if (game) flagPlay(game.id).then((s) => { setGame(s); if (s.status === "finished") { sounds.end(); refreshInfo(); } }).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [game?.id]);

  const onMove = async (from: Key, to: Key) => {
    if (!game || game.status !== "playing" || pending) return;
    const piece = board.get(from as Square);
    const promo = piece?.type === "p" && (to[1] === "8" || to[1] === "1") ? "q" : "";
    const uci = `${from}${to}${promo}`;
    if (safety) {
      // Training wheels for the safety habit: would this move leave something loose or allow mate?
      try {
        const chk = await safetyCheck(fen, uci);
        if (!chk.ok) {
          setWarn({ uci, warnings: chk.warnings });
          setVersion((v) => v + 1); // snap the piece back until you decide
          return;
        }
      } catch {
        /* never block a move on a failed check */
      }
    }
    await send(uci, from, to, promo);
  };

  const send = async (uci: string, from: Key, to: Key, promo: string) => {
    if (!game) return;
    setWarn(null);
    // Your move: sound now.
    try {
      const probe = new Chess(fen);
      playMoveSound(probe.move({ from: from as Square, to: to as Square, promotion: promo ? "q" : undefined }).san);
    } catch {
      /* ignore */
    }
    setPending(uci);
    const started = Date.now();
    try {
      const s = await playMove(game.id, uci);
      // The bot always "thinks" at least a second — feels natural and lets you see your move land.
      const wait = BOT_DELAY_MS - (Date.now() - started);
      if (wait > 0 && s.moves.length > game.moves.length + 1) await new Promise((r) => setTimeout(r, wait));
      setGame(s);
      if (s.moves.length > game.moves.length + 1) playMoveSound(s.sans[s.sans.length - 1]);
      if (s.status === "finished") {
        sounds.end();
        refreshInfo();
      }
    } catch (e) {
      setError(String((e as Error).message ?? e));
    } finally {
      setPending(null);
    }
  };

  const lastUci = pending ?? game?.moves[game.moves.length - 1];
  const myTurn = !!game && game.status === "playing" && !pending && turnColor(board) === game.user_color;

  const config: Config = useMemo(
    () => ({
      fen,
      orientation: game?.user_color ?? (color === "black" ? "black" : "white"),
      turnColor: turnColor(board),
      lastMove: lastUci ? uciSquares(lastUci) : undefined,
      check: board.inCheck(),
      movable: {
        free: false,
        color: myTurn ? game!.user_color : undefined,
        dests: myTurn ? legalDests(board) : new Map(),
        showDests: true,
        events: { after: onMove },
      },
      premovable: { enabled: false },
      highlight: { lastMove: true, check: true },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [fen, game?.id, game?.status, myTurn, lastUci, version, safety],
  );

  // ------------------------------------------------------------------ setup
  if (!game || (game.status === "finished" && game.reason === "abandoned")) {
    return (
      <main className="layout">
        <div className="board-wrap">
          <Board config={config} />
        </div>
        <aside className="panel">
          <h2 style={{ marginTop: 0 }}>Play Dron</h2>
          <p className="muted small">
            It plays 200–400 points above your level and adapts to your results — tough, but beatable. After each game I analyze it and you fix
            your own mistakes right away — they also go into your review queue.
          </p>
          {info && (
            <div className="rating-line">
              <span className="big">{info.rating}</span>
              <span className="muted">your playing strength{info.provisional && " (provisional)"}</span>
            </div>
          )}
          {startLine && startLine.length > 0 && (
            <div className="reason">
              ♟️ Starting from your chosen opening position ({startLine.length} moves).{" "}
              <button className="link" onClick={onClearStart}>start from scratch</button>
            </div>
          )}
          <h3>Your color</h3>
          <div className="seg">
            {(["white", "random", "black"] as Color[]).map((c) => (
              <button key={c} className={color === c ? "on" : ""} onClick={() => setColor(c)}>
                {c === "white" ? "♔ White" : c === "black" ? "♚ Black" : "🎲 Random"}
              </button>
            ))}
          </div>
          <h3>Time control</h3>
          <div className="seg small-seg">
            {["untimed", ...TIME_CONTROLS].map((t) => (
              <button key={t} className={tc === t ? "on" : ""} onClick={() => { setTc(t); setPref("ct.tc", t); }}>
                {t === "untimed" ? "No clock" : t}
              </button>
            ))}
          </div>
          <label className="toggle" style={{ marginTop: 10 }}>
            <input type="checkbox" checked={safety} onChange={(e) => { setSafety(e.target.checked); setPref("ct.safety", e.target.checked ? "on" : "off"); }} />
            Safety check before each move (warns if a move leaves a piece loose or allows mate)
          </label>
          <h3>Bot strength</h3>
          <label className="toggle">
            <input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} />
            Auto — a step above you{info && ` (Bot ${info.suggested_bot}, +${info.stretch})`}
          </label>
          {!auto && (
            <div className="row" style={{ marginTop: 8 }}>
              <input
                type="range"
                min={400}
                max={2800}
                step={50}
                value={custom}
                onChange={(e) => setCustom(Number(e.target.value))}
              />
              <b style={{ minWidth: 48 }}>{custom}</b>
            </div>
          )}
          <div className="controls">
            <button className="primary big-btn" onClick={start}>Start game</button>
          </div>
          {error && <div className="error">{error}</div>}

          {info && info.recent.length > 0 && (
            <>
              <h3>Recent games</h3>
              <ul className="recent">
                {info.recent.map((r) => {
                  const youWhite = r.user_color === "white";
                  const res = r.result === "1/2-1/2" ? "draw" : (r.result === "1-0") === youWhite ? "win" : "loss";
                  return (
                    <li key={r.id}>
                      <span className={`res ${res}`}>{res}</span> vs Bot {r.bot_rating}{" "}
                      <span className="muted small">({r.reason})</span>
                      {r.game_id && (
                        <button className="link small" style={{ marginLeft: 6 }} onClick={() => onOpenGame(r.game_id!)}>review</button>
                      )}
                    </li>
                  );
                })}
              </ul>
            </>
          )}
        </aside>
      </main>
    );
  }

  // --------------------------------------------------------------- playing
  const pairs: string[] = [];
  const offset = new Chess(game.start_fen).turn() === "b" ? 1 : 0;
  const sans = offset ? ["…", ...game.sans] : game.sans;
  for (let i = 0; i < sans.length; i += 2) pairs.push(`${i / 2 + 1}. ${sans[i]} ${sans[i + 1] ?? ""}`);
  const a = game.analysis;
  const delta = ratingBefore !== null && game.status === "finished" ? game.your_rating - ratingBefore : null;

  return (
    <main className="layout">
      <div className="board-wrap">
        <Board config={config} />
      </div>
      <aside className="panel">
        <div className="players">
          <div>
            <b>You</b> <span className="muted">({game.your_rating}, {game.user_color})</span>
          </div>
          <div>
            🤖 <b>Bot {game.bot_rating}</b>
          </div>
        </div>
        {game.opening && <div className="muted small">{game.opening.eco} · {game.opening.name}</div>}
        {game.tournament && <div className="pill gold" style={{ marginTop: 6 }}>Tournament · round {game.tournament.round} of 5</div>}
        {game.clock && <Clocks game={game} onFlag={onFlag} />}
        {warn && (
          <div className="reason warn-box">
            <b>Safety check:</b> {warn.warnings.join("; ")}.
            <div className="controls" style={{ marginTop: 6 }}>
              <button className="small-btn" onClick={() => setWarn(null)}>Take it back</button>
              <button className="small-btn" onClick={() => { const u = warn.uci; void send(u, u.slice(0, 2) as Key, u.slice(2, 4) as Key, u.slice(4)); }}>
                Play it anyway
              </button>
            </div>
          </div>
        )}

        {game.status === "playing" ? (
          <>
            <div className="status">{pending ? "Bot is thinking…" : myTurn ? "Your move" : "…"}</div>
            <div className="controls">
              {confirmResign ? (
                <>
                  <span className="muted">Resign?</span>
                  <button className="primary" onClick={() => resignPlay(game.id).then((s) => { setGame(s); refreshInfo(); })}>
                    Yes, resign
                  </button>
                  <button onClick={() => setConfirmResign(false)}>No</button>
                </>
              ) : (
                <button onClick={() => setConfirmResign(true)}>Resign</button>
              )}
            </div>
          </>
        ) : (
          <div className="card">
            <div className="status" style={{ marginTop: 0 }}>{resultText(game)}</div>
            {delta !== null && (
              <div className="small">
                Playing strength: {game.your_rating}{" "}
                <span className={delta >= 0 ? "delta up" : "delta down"}>
                  {delta >= 0 ? "+" : ""}
                  {delta}
                </span>
              </div>
            )}
            {!game.game_id ? (
              <div className="muted small">Too short to analyze.</div>
            ) : !a?.ready ? (
              <div className="muted small" style={{ marginTop: 8 }}>⏳ Analyzing your game…</div>
            ) : (
              <div style={{ marginTop: 8 }}>
                <div>
                  Accuracy <b>{a.accuracy ?? "—"}%</b> ·{" "}
                  {a.mistakes
                    ? `${a.mistakes} mistake${a.mistakes !== 1 ? "s" : ""} to fix`
                    : "no instructive mistakes found"}
                </div>
                <div className="controls">
                  {a.mistakes > 0 && (
                    <button className="primary" onClick={() => onFix(game.game_id!)}>Fix them now →</button>
                  )}
                  <button onClick={() => onOpenGame(game.game_id!)}>Full review</button>
                </div>
              </div>
            )}
            {game.clock && <TimeUseCard id={game.id} ready={!!a?.ready} />}
            <div className="controls">
              {onStepDone ? (
                <button onClick={onStepDone}>Skip fixing · continue session</button>
              ) : (
                <button onClick={() => setGame(null)}>New game</button>
              )}
            </div>
          </div>
        )}

        <h3>Moves</h3>
        <div className="movelist plain">{pairs.length ? pairs.map((p, i) => <div key={i}>{p}</div>) : <span className="muted">—</span>}</div>
        {error && <div className="error">{error}</div>}
      </aside>
    </main>
  );
}
