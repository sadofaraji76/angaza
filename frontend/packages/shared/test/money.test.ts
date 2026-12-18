import { describe, expect, it } from "vitest";
import { formatTzs, formatTzsFrom, formatTzsRange } from "../src";

describe("money", () => {
  it("formats TZS with comma thousands and no decimals (page style)", () => {
    expect(formatTzs(150000)).toBe("150,000");
    expect(formatTzs(800000)).toBe("800,000");
    expect(formatTzs(1000)).toBe("1,000");
  });

  it("formats package ranges exactly as on the approved page", () => {
    expect(formatTzsRange({ min: 150000, max: 250000 })).toBe("150,000 – 250,000");
    expect(formatTzsRange({ min: 350000, max: 550000 })).toBe("350,000 – 550,000");
    expect(formatTzsFrom(800000)).toBe("800,000");
  });

  it("rejects non-finite amounts", () => {
    expect(() => formatTzs(Number.NaN)).toThrow(RangeError);
  });
});
