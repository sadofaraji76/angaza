import { useLang } from "../../i18n/LanguageProvider";
import { formatTzsFrom, formatTzsRange } from "@angaza/shared";
import { SectionLabel } from "@angaza/ui";

/**
 * "VIFURUSHI" — Starter / Growth / Enterprise pricing.
 * Figures are carried over unchanged (150,000 – 250,000 / 350,000 – 550,000 /
 * from 800,000 TZS) and rendered through the shared Money formatter.
 */
export function Pricing() {
  const { dict } = useLang();

  return (
    <section id="vifurushi" className="ang-section-light" aria-labelledby="vifurushi-h">
      <div className="ang-section">
        <SectionLabel tone="dark">{dict.pricing.label}</SectionLabel>
        <h2 className="ang-h2" id="vifurushi-h">
          {dict.pricing.heading}
        </h2>
        <p className="ang-pricing-intro">{dict.pricing.body}</p>

        <div className="ang-plans">
          {dict.pricing.plans.map((plan) => {
            const dark = plan.name === "Growth";
            const price =
              plan.priceFrom !== undefined
                ? `${dict.pricing.fromPrefix}${formatTzsFrom(plan.priceFrom)}`
                : formatTzsRange({ min: plan.priceMin ?? 0, max: plan.priceMax ?? 0 });
            const unit = plan.unitNote ?? dict.pricing.unit;
            return (
              <div
                className={`ang-plan ${dark ? "ang-plan-dark" : "ang-plan-light"}`}
                key={plan.name}
              >
                <div className="ang-plan-head">
                  <span className="ang-plan-name">{plan.name}</span>
                  {plan.badge && <span className="ang-plan-badge">{plan.badge}</span>}
                </div>
                <div className="ang-plan-price">{price}</div>
                <div className="ang-plan-unit">{unit}</div>
                <div className="ang-plan-desc">{plan.desc}</div>
                <div className="ang-plan-features">
                  {plan.features.map((f) => (
                    <div key={f}>{f}</div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>

        <p className="ang-pricing-includes">{dict.pricing.includes}</p>
      </div>
    </section>
  );
}
