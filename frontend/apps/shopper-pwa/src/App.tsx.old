import { BenefitsStrip } from "./components/landing/BenefitsStrip";
import { ContactCta } from "./components/landing/ContactCta";
import { Hardware } from "./components/landing/Hardware";
import { HeaderNav } from "./components/landing/HeaderNav";
import { Hero } from "./components/landing/Hero";
import { HowItWorks } from "./components/landing/HowItWorks";
import { OperatorConsoleDemo } from "./components/landing/OperatorConsoleDemo";
import { Plan90 } from "./components/landing/Plan90";
import { Pricing } from "./components/landing/Pricing";
import { Problems } from "./components/landing/Problems";
import { SiteFooter } from "./components/landing/SiteFooter";
import { useLang } from "./i18n/LanguageProvider";

/**
 * Angaza landing page — the Shopper PWA entry surface.
 *
 * Section order and anchors mirror the approved landing page exactly:
 * hero → tatizo → jinsi (steps + operator/cart demo + hardware) → vifurushi
 * → mpango → wasiliana → footer. Anchors keep their original Swahili ids
 * (deep links stay stable across both languages).
 */
export function App() {
  const { dict } = useLang();

  return (
    <div className="ang-page">
      <a className="ang-skip-link" href="#main">
        {dict.skipToContent}
      </a>
      <header className="ang-hero-wrap">
        <div className="ang-hero-glow" aria-hidden="true" />
        <HeaderNav />
        <Hero />
        <BenefitsStrip />
      </header>

      <main id="main">
        <Problems />

        <section id="jinsi" className="ang-section-dark" aria-labelledby="jinsi-h">
          <h2 id="jinsi-h" className="ang-sr-only">
            {dict.nav.how}
          </h2>
          <HowItWorks />
          <OperatorConsoleDemo />
          <Hardware />
        </section>

        <Pricing />
        <Plan90 />
        <ContactCta />
      </main>

      <SiteFooter />
    </div>
  );
}
