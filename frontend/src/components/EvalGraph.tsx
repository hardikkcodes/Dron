import type { MouseEvent } from "react";
import type { MoveRow } from "../api";

interface Props {
  moves: MoveRow[];
  userColor: "white" | "black";
  ply: number;
  onSelect: (ply: number) => void;
}

const W = 600;
const H = 90;

/** White's winning chances over the game; dots mark your mistakes. Click to jump. */
export default function EvalGraph({ moves, userColor, ply, onSelect }: Props) {
  const n = moves.length;
  if (n === 0) return null;
  const x = (i: number) => (i / n) * W;
  const y = (win: number) => H - (win / 100) * H;

  const points = [`0,${y(50)}`, ...moves.map((m, i) => `${x(i + 1)},${y(m.win_after)}`)];
  const area = `0,${H} ${points.join(" ")} ${W},${H}`;

  const handleClick = (e: MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const rel = (e.clientX - rect.left) / rect.width;
    onSelect(Math.max(0, Math.min(n, Math.round(rel * n))));
  };

  return (
    <svg className="evalgraph" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" onClick={handleClick}>
      <rect x={0} y={0} width={W} height={H} className="eg-bg" />
      <polygon points={area} className="eg-area" />
      <line x1={0} x2={W} y1={H / 2} y2={H / 2} className="eg-mid" />
      <line x1={x(ply)} x2={x(ply)} y1={0} y2={H} className="eg-cursor" />
      {moves.map((m, i) =>
        m.color === userColor && (m.class === "mistake" || m.class === "blunder") ? (
          <circle key={m.ply} cx={x(i + 1)} cy={y(m.win_after)} r={4} className={`eg-dot ${m.class}`} />
        ) : null,
      )}
    </svg>
  );
}
