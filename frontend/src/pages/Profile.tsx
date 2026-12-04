import Loader from "../components/Loader";
import { useEffect, useState } from "react";
import { getCoachProfile, getProfile, saveCoachProfile, type CoachProfile } from "../api";
import ProfileForm from "../components/ProfileForm";

/** Everything the coach knows about your goals — change it any time. */
export default function Profile({ onSaved }: { onSaved: (p: CoachProfile) => void }) {
  const [value, setValue] = useState<CoachProfile | null>(null);
  const [accounts, setAccounts] = useState<{ lichess: string | null; chesscom: string | null } | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getCoachProfile().then(setValue).catch(() => {});
    getProfile().then(setAccounts).catch(() => {});
  }, []);

  if (!value) return <Loader />;

  const save = async () => {
    const p = await saveCoachProfile(value);
    setValue(p);
    onSaved(p);
    setSaved(true);
    window.setTimeout(() => setSaved(false), 2500);
  };

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Coach profile</h1>
          <p>Your daily plan, puzzle goal and focus all follow these settings.</p>
        </div>
        <div className="row">
          {saved && <span className="pill green">Saved ✓</span>}
          <button className="primary" onClick={save}>Save</button>
        </div>
      </div>
      <div className="grid cols-2">
        <section className="card">
          <ProfileForm value={value} onChange={setValue} sections={["level", "minutes", "days", "focus"]} />
        </section>
        <div className="stack">
          <section className="card">
            <ProfileForm value={value} onChange={setValue} sections={["time", "format", "target", "event"]} />
          </section>
          <section className="card">
            <div className="card-title">Linked accounts</div>
            <div className="small muted">Games are imported from these on the Games page.</div>
            <div className="mini-list" style={{ marginTop: 8 }}>
              <div className="item"><span>Lichess</span><span className="muted">{accounts?.lichess ?? "not linked"}</span></div>
              <div className="item"><span>Chess.com</span><span className="muted">{accounts?.chesscom ?? "not linked"}</span></div>
            </div>
          </section>
          <section className="card flat small muted">
            Everything runs on your computer: Stockfish for analysis, the free Lichess databases for puzzles,
            openings and endgame tablebases. Nothing is uploaded and nothing costs money.
          </section>
        </div>
      </div>
    </div>
  );
}
