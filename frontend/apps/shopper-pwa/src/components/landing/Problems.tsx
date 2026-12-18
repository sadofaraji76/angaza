import { useLang } from "../../i18n/LanguageProvider";
import { SectionLabel } from "@angaza/ui";

/** "TATIZO" — the three online-commerce problems. */
export function Problems() {
  const { dict } = useLang();

  return (
    <section id="tatizo" className="ang-section-light" aria-labelledby="tatizo-h">
      <div className="ang-section">
        <SectionLabel tone="dark">{dict.problems.label}</SectionLabel>
        <h2 className="ang-h2" id="tatizo-h">
          {dict.problems.heading}
        </h2>
        <div className="ang-cards">
          {dict.problems.cards.map((card) => (
            <div className="ang-card-cream" key={card.num}>
              <div className="ang-card-num">{card.num}</div>
              <h3 className="ang-card-title">{card.title}</h3>
              <p className="ang-card-body">{card.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
