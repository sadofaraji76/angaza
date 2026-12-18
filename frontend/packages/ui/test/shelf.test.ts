import { describe, expect, it } from "vitest";
import { brand, generateShelf } from "../src";

describe("generateShelf (ported from the page's demo script)", () => {
  it("is deterministic per seed (same seed → identical shelf)", () => {
    expect(generateShelf(7, 3)).toEqual(generateShelf(7, 3));
  });

  it("produces the requested number of rows with 9 blocks each", () => {
    const shelf = generateShelf(11, 3);
    expect(shelf).toHaveLength(3);
    for (const row of shelf) {
      expect(row.blocks).toHaveLength(9);
    }
  });

  it("keeps block sizes within the script's ranges (w 22–43, h 30–59)", () => {
    for (const row of generateShelf(42, 5)) {
      for (const b of row.blocks) {
        expect(b.w).toBeGreaterThanOrEqual(22);
        expect(b.w).toBeLessThanOrEqual(43);
        expect(b.h).toBeGreaterThanOrEqual(30);
        expect(b.h).toBeLessThanOrEqual(59);
        expect(brand.shelfBlocks).toContain(b.c);
      }
    }
  });

  it("changes the shelf when the seed changes (per-preset camera angle)", () => {
    expect(generateShelf(11, 3)).not.toEqual(generateShelf(11 + 13, 3));
  });
});
