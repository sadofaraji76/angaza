/**
 * i18n primitives for the Angaza frontend (ARCHITECTURE.md: "packages: shared
 * (i18n, Money, permissions map)").
 *
 * Swahili (`sw`) is the source dictionary — copied verbatim from the approved
 * landing page (`Angaza landing page - Angaza — Landing page.html`). English
 * (`en`) mirrors it 1:1; the shared Dictionary type guarantees key parity at
 * compile time, and the parity test in `test/i18n.test.ts` guards it at runtime.
 */

/** Supported interface languages. Swahili is the default (initial market: Tanzania). */
export type Lang = "sw" | "en";

export const LANG_STORAGE_KEY = "angaza.lang";
export const DEFAULT_LANG: Lang = "sw";

export function isLang(value: unknown): value is Lang {
  return value === "sw" || value === "en";
}

/** Minimal browser-like shape so language detection is testable without jsdom. */
export interface LangDetectionSource {
  /** localStorage-like persistence (optional in tests/SSR-less environments). */
  storage?: Pick<Storage, "getItem" | "setItem"> | null;
  /** Languages reported by the browser, e.g. ["en-US", "sw", "en"]. */
  languages?: readonly string[];
}

/** Prefer the user's persisted choice, then a browser language, then Swahili. */
export function resolveInitialLang(source: LangDetectionSource = {}): Lang {
  const stored = source.storage?.getItem(LANG_STORAGE_KEY);
  if (isLang(stored)) return stored;

  for (const tag of source.languages ?? []) {
    const base = tag.toLowerCase().split("-")[0];
    if (isLang(base)) return base;
  }
  return DEFAULT_LANG;
}

/** Persist an explicit language choice (best-effort; storage may throw). */
export function persistLang(lang: Lang, storage?: Pick<Storage, "setItem"> | null): void {
  try {
    storage?.setItem(LANG_STORAGE_KEY, lang);
  } catch {
    // Private browsing / disabled storage: the choice just won't persist.
  }
}

/**
 * Interpolate `{placeholder}` tokens. Deliberately tiny — no runtime i18n
 * framework is needed for two fixed dictionaries.
 */
export function fmt(template: string, vars: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (match, key: string) =>
    key in vars ? String(vars[key]) : match,
  );
}
