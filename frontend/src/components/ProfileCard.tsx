import { useRef, useState } from "react";
import { removeAvatar, saveUserName, uploadAvatar, type UserInfo } from "../api";
import { rankOf } from "../rank";
import { resizeImage, setUser } from "../user";
import Avatar from "./Avatar";

interface Props {
  user: UserInfo | null;
  playRating: number;
  rows: [string, string | number][];
}

/** A Codeforces-style profile box: rank, name in rank colour, your numbers, and your picture. */
export default function ProfileCard({ user, playRating, rows }: Props) {
  const rank = rankOf(playRating);
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(user?.name ?? "");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const file = useRef<HTMLInputElement>(null);

  const run = async (fn: () => Promise<UserInfo>) => {
    setBusy(true);
    setErr(null);
    try {
      setUser(await fn());
    } catch (e) {
      setErr(String((e as Error).message ?? e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card profile-box">
      <div className="profile-main">
        <div className={`rank-title ${rank.cls}`}>{rank.title}</div>
        {editing ? (
          <form
            className="row"
            onSubmit={(e) => {
              e.preventDefault();
              void run(() => saveUserName(name)).then(() => setEditing(false));
            }}
          >
            <input value={name} maxLength={40} autoFocus placeholder="Your name" onChange={(e) => setName(e.target.value)} />
            <button className="primary small-btn" disabled={busy}>Save</button>
            <button type="button" className="small-btn" onClick={() => setEditing(false)}>Cancel</button>
          </form>
        ) : (
          <div className="profile-name">
            <span className={rank.cls}>{user?.name || "Anonymous"}</span>
            <button className="link small" onClick={() => { setName(user?.name ?? ""); setEditing(true); }}>
              [{user?.name ? "edit name" : "add your name"}]
            </button>
          </div>
        )}
        <ul className="profile-rows">
          {rows.map(([k, v]) => (
            <li key={k}>
              <span className="profile-bullet">●</span> {k}: <b>{v}</b>
            </li>
          ))}
        </ul>
        {err && <div className="error">{err}</div>}
      </div>
      <div className="profile-photo">
        <Avatar user={user} size={150} />
        <div className="row small" style={{ justifyContent: "center", gap: 10 }}>
          <button className="link" disabled={busy} onClick={() => file.current?.click()}>
            {user?.avatar ? "Change photo" : "Upload photo"}
          </button>
          {user?.avatar && (
            <button className="link" disabled={busy} onClick={() => void run(removeAvatar)}>Remove</button>
          )}
        </div>
        <input
          ref={file}
          type="file"
          accept="image/*"
          hidden
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (f) void run(async () => uploadAvatar(await resizeImage(f)));
          }}
        />
      </div>
    </section>
  );
}
