import { useEffect, useState } from "react";
import { getAssessments, startAssessment, type AssessOverview, type TestResult } from "../api";
import Loader, { ErrorState } from "../components/Loader";
import Radar from "../components/Radar";
import { LEVEL_CLASS } from "../rank";
import TestRunner from "./TestRunner";

type Kind = "placement" | "exam" | "monthly" | "contest";

/** Placement test, level exam, monthly skills check and the weekly Dron Round — all in one place. */
export default function Assessments() {
  const [o, setO] = useState<AssessOverview | null>(null);
  const [running, setRunning] = useState<Kind | null>(null);
  const [last, setLast] = useState<TestResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    getAssessments().then(setO).catch((e) => setError(String(e.message ?? e)));
  }, [nonce]);

  if (running) {
    return (
      <TestRunner key={running} unitId={running} kind={running} start={() => startAssessment(running)}
        onDone={(r) => { setLast(r); setRunning(null); setNonce((n) => n + 1); window.scrollTo({ top: 0 }); }} />
    );
  }
  if (error) return <ErrorState message={error} onRetry={() => { setError(null); setNonce((n) => n + 1); }} />;
  if (!o) return <Loader />;

  const m = (last?.kind === "monthly" ? last : o.monthly) ?? null;
  const axesOf = (t: TestResult | null) => (t?.tracks ?? []).map((x) => x.title);
  const vals = (arr?: { title: string; score: number }[] | null) => Object.fromEntries((arr ?? []).map((x) => [x.title, x.score]));
  const contest = o.contest;
  const lv = o.level;

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Assessments</h1>
          <p>Find your level, earn promotions, track your skills month by month, and compete in the weekly Dron Round.</p>
        </div>
      </div>

      {last && (
        <section className="card titled">
          <div className="box-title"><span>Result</span></div>
          <div style={{ margin: "0 12px" }}>
            {last.kind === "placement" && <p>Your placement: <b className={LEVEL_CLASS[last.placement_level ?? 0]}>Level {(last.placement_level ?? 0) + 1} · {last.placement_title}</b>. The course now starts there; earlier units you haven't shown yet stay available as gaps.</p>}
            {last.kind === "exam" && <p>{last.passed ? <>Passed! You're promoted to <b>{last.promoted_to}</b>.</> : <>Not yet — you need {last.pass_pct}%. Keep working on this level's units and try again.</>}</p>}
            {last.kind === "contest" && <p><b>{last.points}</b> of {last.max_points} points · contest rating <b>{last.rating_after}</b>{last.rating_before ? ` (${(last.rating_after ?? 0) - last.rating_before >= 0 ? "+" : ""}${(last.rating_after ?? 0) - last.rating_before})` : ""}.</p>}
            {last.kind === "monthly" && <p>Your radar is updated below.</p>}
          </div>
        </section>
      )}

      <div className="grid cols-2">
        <section className="card titled">
          <div className="box-title"><span>Placement test</span></div>
          <p className="small" style={{ margin: "0 12px" }}>20 positions in five difficulty bands. Your level is the highest band where you score 60% or more.</p>
          {o.placement && <p className="small" style={{ margin: "6px 12px" }}>Last result: <b>Level {(o.placement.placement_level ?? 0) + 1} · {o.placement.placement_title}</b></p>}
          <div className="box-foot"><button onClick={() => setRunning("placement")}>{o.placement ? "Retake" : "Take the placement test"} »</button></div>
        </section>

        <section className="card titled">
          <div className="box-title"><span>Level exam</span><span className="box-title-side">level {lv.index + 1} · {Math.round(lv.progress * 100)}% done</span></div>
          <p className="small" style={{ margin: "0 12px" }}>20 positions from <b className={LEVEL_CLASS[lv.index]}>Level {lv.index + 1} · {lv.title}</b> at its target rating. Pass with 75% to be promoted — even if some units are still open.</p>
          {o.exams[0] && <p className="small" style={{ margin: "6px 12px" }}>Last exam: {o.exams[0].score}/{o.exams[0].total} ({o.exams[0].passed ? "passed" : "not yet"})</p>}
          <div className="box-foot"><button className="primary" onClick={() => setRunning("exam")}>Take the Level {lv.index + 1} exam »</button></div>
        </section>

        <section className="card titled">
          <div className="box-title"><span>Monthly skills check</span>{o.monthly_due && <span className="pill gold">due</span>}</div>
          {m?.tracks ? (
            <div className="radar-wrap">
              <Radar axes={axesOf(m)} current={vals(m.tracks)} previous={m.previous ? vals(m.previous) : null} />
              <ul className="link-list small">{m.tracks.map((x) => <li key={x.key}>{x.title}: <b>{x.score}%</b></li>)}</ul>
            </div>
          ) : (
            <p className="small" style={{ margin: "0 12px" }}>30 positions across six skills: tactics, calculation, endgames, defence, board safety and your openings.</p>
          )}
          <div className="box-foot"><button onClick={() => setRunning("monthly")}>{o.monthly ? "Take this month's check" : "Take the first check"} »</button></div>
        </section>

        <section className="card titled">
          <div className="box-title"><span>Dron Round {contest.week}</span><span className="box-title-side">rating {contest.rating ?? "—"}</span></div>
          <p className="small" style={{ margin: "0 12px" }}>The same 10 puzzles all week, getting harder. Points for every solve (more for hard ones and fast ones). One attempt per week.</p>
          {contest.history.length > 0 && (
            <table className="datatable" style={{ marginTop: 8 }}>
              <thead><tr><th>Week</th><th>Points</th><th>Rating</th></tr></thead>
              <tbody>{contest.history.slice(-5).reverse().map((h) => <tr key={h.week}><td>{h.week}</td><td>{h.points}</td><td>{h.rating}</td></tr>)}</tbody>
            </table>
          )}
          <div className="box-foot">
            {contest.taken ? <span className="muted small">Played this week — a new round starts Monday.</span>
              : <button className="primary" onClick={() => setRunning("contest")}>Play this week's round »</button>}
          </div>
        </section>
      </div>
    </div>
  );
}
