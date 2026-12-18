import { useLang } from "../../i18n/LanguageProvider";

/** Site footer — brand tagline, founder credit and contact line. */
export function SiteFooter() {
  const { dict } = useLang();

  return (
    <footer className="ang-footer">
      <div className="ang-footer-inner">
        <div className="ang-footer-brand">
          <span className="ang-footer-name">{dict.brand.name}</span>
          <span>{dict.brand.tagline}</span>
        </div>
        <div className="ang-footer-contact">
          {dict.footer.role}
          <br />
          {dict.footer.contact}
        </div>
      </div>
    </footer>
  );
}
