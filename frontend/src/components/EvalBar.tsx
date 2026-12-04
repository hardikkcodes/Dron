interface Props {
  share: number; // White's share, 0..1
  orientation: "white" | "black";
  label?: string;
}

export default function EvalBar({ share, orientation, label }: Props) {
  return (
    <div className={`evalbar ${orientation}`} title={label}>
      <div className="evalbar-white" style={{ height: `${share * 100}%` }} />
    </div>
  );
}
