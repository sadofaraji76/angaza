import type { ShelfBlock } from "./tokens";
import { brand } from "./tokens";

/**
 * Deterministic pseudo-random shelf generator, ported 1:1 from the supplied
 * landing page's embedded demo script (`DCLogic.shelf`). The page used a
 * seeded LCG so the same seed always renders the same shelf; that behaviour
 * is preserved so the visual reference stays stable.
 */

export interface ShelfRow {
  blocks: ShelfBlock[];
}

export function generateShelf(seed: number, rows: number): ShelfRow[] {
  const cols = brand.shelfBlocks;
  let x = seed;
  const rnd = () => {
    x = (x * 9301 + 49297) % 233280;
    return x / 233280;
  };
  return Array.from({ length: rows }, () => ({
    blocks: Array.from(
      { length: 9 },
      (): ShelfBlock => ({
        w: 22 + Math.floor(rnd() * 22),
        h: 30 + Math.floor(rnd() * 30),
        c: cols[Math.floor(rnd() * cols.length)],
      }),
    ),
  }));
}
