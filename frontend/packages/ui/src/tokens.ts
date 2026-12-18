/**
 * Angaza brand design tokens, extracted verbatim from the approved landing
 * page ("Angaza landing page - Angaza — Landing page.html").
 */

export const brand = {
  /** Deep navy — page background, dark sections, footer. */
  navy: "#0B1626",
  /** Amber/gold — primary accent, CTA section background. */
  gold: "#FFB020",
  /** Live-stream red — LIVE badges. */
  live: "#FF5A45",
  /** Warm cream — light section background. */
  cream: "#FFF8EA",
  /** Console panel navy. */
  consoleNavy: "#13253D",
  /** Deep ink text on cream. */
  ink: "#14202F",
  /** Brown accent for labels on cream sections. */
  brown: "#8A4B00",
  /** Body text on dark sections. */
  gray: "#A9B6C8",
  /** Secondary body text on dark sections. */
  grayLight: "#C9D4E3",
  /** Headline text on dark sections. */
  white: "#F4F7FB",
  /** Card borders on cream sections. */
  creamBorder: "#E8DBBE",
  /** Simulated shelf gradient (top → bottom) + shelf edge wood. */
  shelfGradientTop: "#2B2118",
  shelfGradientBottom: "#171210",
  shelfWood: "#6E5638",
  /** Simulated product block palette (from the page's demo script). */
  shelfBlocks: ["#E8B04A", "#D9532E", "#3E8E7E", "#F2E6C9", "#2F5D9B", "#C9A06A"],
} as const;

/** Simulated shelf block, as produced by the page's demo generator. */
export interface ShelfBlock {
  w: number;
  h: number;
  c: string;
}
