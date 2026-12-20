import { useState } from "react";
import { useLang } from "../../i18n/LanguageProvider";
import { AngazaLogo, PillLink } from "@angaza/ui";
import { LanguageToggle } from "./LanguageToggle";

/** Top navigation + brand, carried over from the approved page. */
export function HeaderNav() {
  const { dict } = useLang();
  const [open, setOpen] = useState(false);

  return (
    <div className="ang-container">
      <div className="ang-nav-row">
        <a className="ang-brand" href="#juu" aria-label="ANGAZA">
          <AngazaLogo size={34} />
          <span className="ang-brand-name">{dict.brand.name}</span>
        </a>

        <button
          type="button"
          className="ang-nav-burger"
          aria-expanded={open}
          aria-controls="ang-nav-links"
          aria-label="Menu"
          onClick={() => setOpen((v) => !v)}
        >
          ☰
        </button>

        <nav className="ang-nav" aria-label={dict.langSwitch.label}>
          <div
            id="ang-nav-links"
            className={`ang-nav-links${open ? " is-open" : ""}`}
          >
            <a href="#tatizo">{dict.nav.problem}</a>
            <a href="#jinsi">{dict.nav.how}</a>
            <a href="#vifurushi">{dict.nav.packages}</a>
            <a href="#mpango">{dict.nav.plan}</a>
          </div>

          <span className="ang-nav-right">
            <LanguageToggle />
            <PillLink variant="gold" href="https://wa.me/255693546400">
              {dict.nav.cta}
            </PillLink>
          </span>
        </nav>
      </div>
    </div>
  );
}
