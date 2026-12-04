import { useEffect, useMemo, useRef } from "react";
import { Chessground } from "chessground";
import type { Api } from "chessground/api";
import type { Config } from "chessground/config";
import type { DrawShape } from "chessground/draw";
import type { Key } from "chessground/types";

interface Props {
  config: Config;
  shapes?: DrawShape[];
  className?: string;
}

/** React wrapper around the Lichess chessground board. Redraws itself when its size changes. */
export default function Board({ config, shapes = [], className = "board" }: Props) {
  const el = useRef<HTMLDivElement>(null);
  const api = useRef<Api | null>(null);

  useEffect(() => {
    if (!el.current) return;
    api.current = Chessground(el.current, config);
    const ro = new ResizeObserver(() => api.current?.redrawAll());
    ro.observe(el.current);
    return () => {
      ro.disconnect();
      api.current?.destroy();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    api.current?.set(config);
  }, [config]);

  useEffect(() => {
    api.current?.setAutoShapes(shapes);
  }, [shapes]);

  return <div ref={el} className={className} />;
}

/** Static thumbnail of a position. */
export function MiniBoard({ fen, orientation = "white", arrow }: { fen: string; orientation?: "white" | "black"; arrow?: string | null }) {
  const config = useMemo<Config>(
    () => ({ fen, orientation, viewOnly: true, coordinates: false, drawable: { enabled: false, visible: true } }),
    [fen, orientation],
  );
  const shapes = useMemo<DrawShape[]>(
    () => (arrow ? [{ orig: arrow.slice(0, 2) as Key, dest: arrow.slice(2, 4) as Key, brush: "green" }] : []),
    [arrow],
  );
  return <Board className="board mini" config={config} shapes={shapes} />;
}

export type { Key };
