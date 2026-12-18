import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import {
  DEFAULT_LANG,
  en,
  persistLang,
  resolveInitialLang,
  sw,
  type Dictionary,
  type Lang,
} from "@angaza/shared";

export interface LanguageContextValue {
  lang: Lang;
  dict: Dictionary;
  setLang: (lang: Lang) => void;
}

const LanguageContext = createContext<LanguageContextValue | null>(null);

const dictionaries: Record<Lang, Dictionary> = { sw, en };

export interface LanguageProviderProps {
  children: ReactNode;
}

/**
 * Swahili-first bilingual provider (initial market: Tanzania). The choice is
 * persisted in localStorage, mirrors into <html lang> and the document title
 * (official approved headline per language), and is fully testable — the
 * initial language can be overridden via props for tests/SSR-less renders.
 */
export function LanguageProvider({ children }: LanguageProviderProps) {
  const [lang, setLangState] = useState<Lang>(() =>
    resolveInitialLang({
      storage: typeof localStorage === "undefined" ? null : localStorage,
      languages: typeof navigator === "undefined" ? [] : navigator.languages,
    }),
  );

  const dict = dictionaries[lang];

  useEffect(() => {
    document.documentElement.lang = lang;
    document.title = dict.meta.title;
    const meta = document.querySelector<HTMLMetaElement>('meta[name="description"]');
    if (meta) meta.content = dict.meta.description;
  }, [lang, dict]);

  const setLang = useCallback((next: Lang) => {
    setLangState(next);
    persistLang(next, typeof localStorage === "undefined" ? null : localStorage);
  }, []);

  const value = useMemo(() => ({ lang, dict, setLang }), [lang, dict, setLang]);

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLang(): LanguageContextValue {
  const ctx = useContext(LanguageContext);
  if (!ctx) throw new Error("useLang must be used inside <LanguageProvider>");
  return ctx;
}

export { DEFAULT_LANG };
