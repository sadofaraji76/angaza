import { describe, expect, it } from "vitest";
import { en, sw, fmt, resolveInitialLang, persistLang } from "../src";

/**
 * Runtime parity guard: the Dictionary type pins object keys at compile time,
 * but array lengths (cards/steps/plans/months/presets) are not pinned, so
 * they are checked here.
 */

type Shape = "s" | 0 | true | null | Shape[] | { [k: string]: Shape };

/** Reduce a dictionary to its structural skeleton (keys + array lengths). */
function shape(value: unknown): Shape {
  if (value === null) return null;
  if (typeof value === "string") return "s";
  if (typeof value === "number") return 0;
  if (typeof value === "boolean") return true;
  if (Array.isArray(value)) return value.map(shape);
  if (typeof value === "object" && value !== null) {
    const out: Record<string, Shape> = {};
    for (const key of Object.keys(value as object).sort()) {
      out[key] = shape((value as Record<string, unknown>)[key]);
    }
    return out;
  }
  throw new Error(`Unexpected dictionary value: ${String(value)}`);
}

describe("landing dictionaries", () => {
  it("en mirrors the exact key/shape structure of sw", () => {
    expect(shape(en)).toEqual(shape(sw));
  });

  it("keeps the approved official headlines", () => {
    expect(sw.meta.title).toBe("Angaza — Tazama Bidhaa. Nunua Moja kwa Moja.");
    expect(en.meta.title).toBe("Angaza — See Products. Shop Live.");
    expect(sw.hero.titleTop).toBe("Tazama Bidhaa.");
    expect(sw.hero.titleGold).toBe("Nunua Moja kwa Moja.");
    expect(en.hero.titleTop).toBe("See Products.");
    expect(en.hero.titleGold).toBe("Shop Live.");
  });

  it("preserves the supplied pricing figures in both languages", () => {
    for (const dict of [sw, en]) {
      expect(dict.pricing.plans.map((p) => [p.priceMin, p.priceMax])).toEqual([
        [150000, 250000],
        [350000, 550000],
        [undefined, undefined],
      ]);
      expect(dict.pricing.plans[2].priceFrom).toBe(800000);
    }
  });

  it("preserves contact details in both languages", () => {
    for (const dict of [sw, en]) {
      expect(dict.contact.whatsappHref).toBe("https://wa.me/255693546400");
      expect(dict.contact.whatsapp).toContain("+255 693 546 400");
      expect(dict.contact.emailHref).toBe("mailto:safarigoglobal@gmail.com");
      expect(dict.footer.contact).toContain("safarigoglobal@gmail.com");
    }
  });

  it("preserves the English brand tagline in both languages", () => {
    expect(sw.brand.tagline).toBe("See the Shelf. Order Live.");
    expect(en.brand.tagline).toBe("See the Shelf. Order Live.");
  });

  it("keeps all ten supplied content sections present in both languages", () => {
    for (const dict of [sw, en]) {
      expect(dict.hero.body.length).toBeGreaterThan(0);
      expect(dict.problems.cards).toHaveLength(3);
      expect(dict.how.steps).toHaveLength(4);
      expect(dict.demo.presets).toHaveLength(4);
      expect(dict.hardware.cards).toHaveLength(4);
      expect(dict.pricing.plans).toHaveLength(3);
      expect(dict.plan.months).toHaveLength(3);
      expect(dict.benefits).toHaveLength(4);
      expect(dict.contact.body.length).toBeGreaterThan(0);
      expect(dict.footer.role.length).toBeGreaterThan(0);
    }
  });
});

describe("fmt", () => {
  it("interpolates tokens", () => {
    expect(fmt("Bidhaa {count}", { count: 3 })).toBe("Bidhaa 3");
    expect(fmt("{count} items", { count: 3 })).toBe("3 items");
    expect(fmt("Rafu {k} · {name}", { k: "2", name: "Oil & Sugar" })).toBe(
      "Rafu 2 · Oil & Sugar",
    );
  });

  it("leaves unknown tokens intact rather than dropping them", () => {
    expect(fmt("Hello {who}", {})).toBe("Hello {who}");
  });
});

describe("resolveInitialLang", () => {
  const store = () => {
    let value: string | null = null;
    return {
      getItem: () => value,
      setItem: (_k: string, v: string) => {
        value = v;
      },
    };
  };

  it("prefers the persisted choice", () => {
    const s = store();
    persistLang("en", s);
    expect(resolveInitialLang({ storage: s, languages: ["sw-TZ"] })).toBe("en");
  });

  it("falls back to the browser language, then Swahili", () => {
    expect(resolveInitialLang({ languages: ["en-US", "en"] })).toBe("en");
    expect(resolveInitialLang({ languages: ["sw-TZ", "en"] })).toBe("sw");
    expect(resolveInitialLang({ languages: ["fr-FR"] })).toBe("sw");
    expect(resolveInitialLang({})).toBe("sw");
  });

  it("ignores corrupted storage values", () => {
    const s = { ...store(), getItem: () => "klingon" };
    expect(resolveInitialLang({ storage: s, languages: ["en"] })).toBe("en");
  });
});
