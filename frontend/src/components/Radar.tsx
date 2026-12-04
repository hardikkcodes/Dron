/** A simple radar chart (0–100 per axis), current vs previous, in plain SVG. */
export default function Radar({ axes, current, previous }: {
  axes: string[]; current: Record<string, number>; previous?: Record<string, number> | null;
}) {
  const size = 260, c = size / 2, r = 95;
  const pt = (i: number, v: number) => {
    const a = -Math.PI / 2 + (2 * Math.PI * i) / axes.length;
    return [c + Math.cos(a) * r * (v / 100), c + Math.sin(a) * r * (v / 100)];
  };
  const poly = (vals: Record<string, number>) => axes.map((k, i) => pt(i, vals[k] ?? 0).join(",")).join(" ");
  return (
    <svg viewBox={`0 0 ${size} ${size}`} className="radar" role="img" aria-label="Skills radar">
      {[25, 50, 75, 100].map((g) => (
        <polygon key={g} points={axes.map((_, i) => pt(i, g).join(",")).join(" ")} fill="none" stroke="#d4d4d4" />
      ))}
      {axes.map((k, i) => {
        const [x, y] = pt(i, 100);
        const [lx, ly] = pt(i, 122);
        return (
          <g key={k}>
            <line x1={c} y1={c} x2={x} y2={y} stroke="#d4d4d4" />
            <text x={lx} y={ly} textAnchor="middle" dominantBaseline="middle" fontSize="10" fill="#333">{k}</text>
          </g>
        );
      })}
      {previous && <polygon points={poly(previous)} fill="rgba(154,154,154,0.15)" stroke="#9a9a9a" strokeDasharray="4 3" />}
      <polygon points={poly(current)} fill="rgba(59,89,152,0.25)" stroke="#3b5998" strokeWidth="2" />
    </svg>
  );
}
