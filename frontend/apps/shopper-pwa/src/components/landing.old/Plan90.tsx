import { useLang } from "../../i18n/LanguageProvider";
import { SectionLabel } from "@angaza/ui";

/** "MPANGO WA SIKU 90" — the three-month implementation plan. */
export function Plan90() {
  const { dict } = useLang();

  return (
    <section id="mpango" className="ang-section-dark" aria-labelledby="mpango-h">
      <div className="ang-section">
        <SectionLabel tone="light">{dict.plan.label}</SectionLabel>
        <h2 className="ang-h2" id="mpango-h">
          {dict.plan.heading}
        </h2>
        <div className="ang-months">
          {dict.plan.months.map((month) => (
            <div className="ang-month" key={month.kicker}>
              <div className="ang-month-kicker">{month.kicker}</div>
              <h3 className="ang-month-title">{month.title}</h3>
              <ul className="ang-month-list">
                {month.items.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
