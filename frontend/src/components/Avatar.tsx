import type { UserInfo } from "../api";

/** Your display picture, or your initial on a plain tile when there isn't one. */
export default function Avatar({ user, size = 32, className = "" }: { user: UserInfo | null; size?: number; className?: string }) {
  const initial = (user?.name || "?").trim().charAt(0).toUpperCase() || "?";
  return user?.avatar ? (
    <img className={`avatar ${className}`} src={user.avatar} alt={user.name || "You"} width={size} height={size} />
  ) : (
    <span className={`avatar avatar-empty ${className}`} style={{ width: size, height: size, fontSize: size * 0.45 }} aria-hidden="true">
      {initial}
    </span>
  );
}
