import { useLang } from "../../i18n/LanguageProvider";
import type { Lang } from "@angaza/shared";

/** Swahili ⇄ English segmented toggle. The active option is aria-pressed. */
export function LanguageToggle() {
  const { lang, dict, setLang } = useLang();

  const options: Array<{ code: Lang; label: string }> = [
    { code: "sw", label: dict.langSwitch.sw },
    { code: "en", label: dict.langSwitch.en },
  ];

  return (
    <span className="ang-lang" role="group" aria-label={dict.langSwitch.label}>
      {options.map((opt) => (
        <button
          key={opt.code}
          type="button"
          className="ang-lang-btn"
          aria-pressed={lang === opt.code}
          lang={opt.code}
          onClick={() => setLang(opt.code)}
        >
          {opt.label}
        </button>
      ))}
    </span>
  );
}
