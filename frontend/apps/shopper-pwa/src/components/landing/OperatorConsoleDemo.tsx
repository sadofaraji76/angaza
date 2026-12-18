import { useState } from "react";
import { useLang } from "../../i18n/LanguageProvider";
import { fmt } from "@angaza/shared";
import { LiveBadge } from "@angaza/ui";
import { shelf, ShelfView } from "./ShelfView";

const MAX_CART_ITEMS = 5;

/**
 * Operator console + customer cart demonstration.
 *
 * Interactive behaviour is ported 1:1 from the supplied landing page's
 * embedded demo script: four shelf presets, per-preset product pin buttons
 * (basket capped at 5), a live-region cart and a clear action.
 *
 * This is a self-contained illustration. It performs no API calls, creates
 * no real order and touches no authenticated workflow — the DEMO/MFANO chip
 * and the caption keep it visually separate from production app surfaces.
 */
export function OperatorConsoleDemo() {
  const { dict } = useLang();
  const demo = dict.demo;

  const [active, setActive] = useState(0);
  const [cart, setCart] = useState<string[]>([]);

  const preset = demo.presets[active];

  const pin = (name: string) => {
    setCart((c) => (c.length < MAX_CART_ITEMS ? [...c, name] : c));
  };

  const feedLabel = fmt(demo.feedLabel, { k: preset.k, name: preset.name });

  return (
    <div>
      <div className="ang-demo-row">
        <div className="ang-console">
          <div className="ang-console-head">
            <span className="ang-console-title-row">
              <span className="ang-console-title">{demo.consoleTitle}</span>
              <span className="ang-demo-chip">{demo.demoBadge}</span>
            </span>
            <span>{demo.consoleHint}</span>
          </div>

          <div className="ang-console-feed">
            <ShelfView rows={shelf(11 + active * 13, 3)} />
            <div className="ang-feed-overlay">
              <LiveBadge>{demo.live}</LiveBadge>
              <span className="ang-feed-tag ang-feed-tag-dark">{feedLabel}</span>
            </div>
          </div>

          <div className="ang-presets" role="group" aria-label={demo.consoleTitle}>
            {demo.presets.map((p, i) => (
              <button
                key={p.k}
                type="button"
                className={`ang-preset ${i === active ? "ang-preset-active" : "ang-preset-inactive"}`}
                aria-pressed={i === active}
                onClick={() => setActive(i)}
              >
                <span className="ang-preset-k" aria-hidden="true">
                  {p.k}
                </span>
                {p.name}
              </button>
            ))}
          </div>

          <div className="ang-pin-row">
            <span className="ang-pin-label">{demo.pinLabel}</span>
            {preset.items.map((name) => (
              <button
                key={name}
                type="button"
                className="ang-pin-btn"
                onClick={() => pin(name)}
                aria-label={fmt(demo.pinAria, { name })}
              >
                + {name}
              </button>
            ))}
          </div>
        </div>

        <div className="ang-demo-phone">
          <div className="ang-demo-phone-head">
            <span className="ang-demo-phone-title-row">
              <span className="ang-demo-phone-title">{demo.phoneTitle}</span>
              <span className="ang-demo-chip">{demo.demoBadge}</span>
            </span>
            <span className="ang-demo-phone-order-id">{demo.orderId}</span>
          </div>

          <div aria-live="polite" aria-label={demo.phoneTitle}>
            {cart.length === 0 && <div className="ang-empty-cart">{demo.emptyCart}</div>}
            <div className="ang-cart-rows">
              {cart.map((name, i) => (
                <div className="ang-cart-row" key={`${name}-${i}`}>
                  <span>{name}</span>
                  <span className="ang-cart-qty">×1</span>
                </div>
              ))}
            </div>
          </div>

          <div className="ang-demo-phone-spacer" />

          {cart.length > 0 && (
            <div className="ang-cart-footer">
              <span>{fmt(demo.itemCount, { count: cart.length })}</span>
              <button type="button" className="ang-cart-clear" onClick={() => setCart([])}>
                {demo.clear}
              </button>
            </div>
          )}
          <div className="ang-demo-pay">{demo.pay}</div>
        </div>
      </div>
      <p className="ang-demo-note">{demo.demoNote}</p>
    </div>
  );
}
