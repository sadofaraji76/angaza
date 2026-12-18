/**
 * Money formatting for Tanzanian Shilling amounts (initial market: Tanzania,
 * TZS — no decimals, thousands separated by commas, exactly as printed on the
 * approved landing page: "150,000 – 250,000").
 */

export interface TzRange {
  min: number;
  max: number;
}

export function formatTzs(amount: number): string {
  if (!Number.isFinite(amount)) {
    throw new RangeError(`Cannot format non-finite amount: ${amount}`);
  }
  return amount.toLocaleString("en-US");
}

/** "150,000 – 250,000" (en dash with spaces, as on the approved page). */
export function formatTzsRange({ min, max }: TzRange): string {
  return `${formatTzs(min)} – ${formatTzs(max)}`;
}

/** "Kuanzia 800,000" / "From 800,000" — prefix supplied by the caller. */
export function formatTzsFrom(amount: number): string {
  return formatTzs(amount);
}
