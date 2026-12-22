import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { sw } from './sw';
import { en } from './en';

type Lang = 'sw' | 'en';
const DICTS: any = { sw, en };
const KEY = 'angaza.lang';

type Ctx = {
  lang: Lang;
  setLang: (l: Lang) => void;
  toggle: () => void;
  t: (p: string, v?: Record<string, string | number>) => string;
};

const C = createContext<Ctx | null>(null);

function resolve(d: any, p: string) {
  return p.split('.').reduce((a, k) => (a ? a[k] : undefined), d) ?? p;
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(() => {
    const s = localStorage.getItem(KEY);
    if (s === 'sw' || s === 'en') return s;
    return navigator.language.startsWith('en') ? 'en' : 'sw';
  });

  useEffect(() => {
    localStorage.setItem(KEY, lang);
    document.documentElement.lang = lang;
  }, [lang]);

  const t = (p: string, v?: Record<string, string | number>) => {
    let s = resolve(DICTS[lang], p);
    if (v) {
      for (const [k, val] of Object.entries(v)) {
        s = s.replace(new RegExp(`\\{${k}\\}`, 'g'), String(val));
      }
    }
    return s;
  };

  const value = useMemo(() => ({
    lang,
    setLang: setLangState,
    toggle: () => setLangState(v => (v === 'sw' ? 'en' : 'sw')),
    t
  }), [lang]);

  return <C.Provider value={value}>{children}</C.Provider>;
}

export function useI18n() {
  const c = useContext(C);
  if (!c) throw new Error('useI18n must be inside I18nProvider');
  return c;
}
