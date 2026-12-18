import { useLang } from "../../i18n/LanguageProvider";
import { AngazaLogo, PillLink } from "@angaza/ui";
import { LanguageToggle } from "./LanguageToggle";

/** Top navigation + brand, carried over from the approved page. */
export function HeaderNav() {
  const { dict } = useLang();

  return (
    <div className="ang-container">
      <div className="ang-nav-row">
        <a className="ang-brand" href="#juu" aria-label="ANGAZA">
          <AngazaLogo size={34} />
          <span className="ang-brand-name">{dict.brand.name}</span>
        </a>
        <nav className="ang-nav" aria-label={dict.langSwitch.label}>
          <a href="#tatizo">{dict.nav.problem}</a>
          <a href="#jinsi">{dict.nav.how}</a>
          <a href="#vifurushi">{dict.nav.packages}</a>
          <a href="#mpango">{dict.nav.plan}</a>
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
