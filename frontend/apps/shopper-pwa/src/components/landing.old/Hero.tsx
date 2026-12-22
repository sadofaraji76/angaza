import { useLang } from "../../i18n/LanguageProvider";
import { LiveBadge, PillLink } from "@angaza/ui";
import { shelf, ShelfView } from "./ShelfView";

/**
 * Hero section (nav lives in HeaderNav). Headline uses the official approved
 * brand copy; the rest of the copy is carried over verbatim from the
 * supplied landing page. The phone mock is a static illustration of the
 * customer screen ("Mfano wa skrini ya mteja") — not a live app surface.
 */
export function Hero() {
  const { dict } = useLang();
  const m = dict.hero.phoneMock;

  return (
    <div className="ang-container">
      <div id="juu" className="ang-hero">
        <div className="ang-hero-copy">
          <p className="ang-hero-badge">
            <span className="ang-hero-badge-dot" aria-hidden="true" />
            {dict.hero.badge}
          </p>
          <h1 className="ang-hero-h1">
            {dict.hero.titleTop}
            <br />
            <span className="ang-hero-h1-gold">{dict.hero.titleGold}</span>
          </h1>
          <p className="ang-hero-body">{dict.hero.body}</p>
          <div className="ang-hero-ctas">
            <PillLink variant="hero" href="https://wa.me/255693546400">
              {dict.hero.ctaPrimary}
            </PillLink>
            <PillLink variant="outline" href="#vifurushi">
              {dict.hero.ctaSecondary}
            </PillLink>
          </div>
          <p className="ang-hero-note">{dict.hero.note}</p>
        </div>

        <div className="ang-hero-mock">
          <div
            className="ang-phone"
            role="img"
            aria-label={`${m.caption} — ${m.orderTitle}: ${m.item1}, ${m.item2}`}
          >
            <div className="ang-phone-feed">
              <ShelfView rows={shelf(7, 3)} />
              <div className="ang-feed-overlay">
                <LiveBadge>{m.live}</LiveBadge>
                <span className="ang-feed-tag">{m.feed}</span>
              </div>
              <span className="ang-phone-zoom" aria-hidden="true" />
            </div>
            <div className="ang-phone-order">
              <div className="ang-phone-order-head">
                <span>{m.orderTitle}</span>
                <span className="ang-phone-order-id">{m.orderId}</span>
              </div>
              <div className="ang-phone-order-item">
                <span>{m.item1}</span>
                <span className="ang-phone-order-qty">×1</span>
              </div>
              <div className="ang-phone-order-item">
                <span>{m.item2}</span>
                <span className="ang-phone-order-qty">×1</span>
              </div>
              <div className="ang-phone-order-pay">{m.payButton}</div>
            </div>
          </div>
          <span className="ang-phone-caption">{m.caption}</span>
        </div>
      </div>
    </div>
  );
}
