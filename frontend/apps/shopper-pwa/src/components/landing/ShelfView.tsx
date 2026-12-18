import type { CSSProperties } from "react";
import { generateShelf, type ShelfRow } from "@angaza/ui";

/**
 * The simulated shop shelf — the animated illustration used by the hero phone
 * mock and the operator console demo. Geometry and palette are ported 1:1
 * from the supplied landing page (deterministic per seed, like the original).
 */
export function ShelfView({
  rows,
  style,
}: {
  rows: ShelfRow[];
  style?: CSSProperties;
}) {
  return (
    <div style={style}>
      {rows.map((row, i) => (
        <div className="ang-shelf-row" key={i}>
          {row.blocks.map((b, j) => (
            <div
              key={j}
              className="ang-shelf-block"
              style={{ width: `${b.w}px`, height: `${b.h}px`, background: b.c }}
            />
          ))}
        </div>
      ))}
    </div>
  );
}

/** Convenience wrapper matching the page's `shelf(seed, rows)` usage. */
export function shelf(seed: number, rows: number): ShelfRow[] {
  return generateShelf(seed, rows);
}
