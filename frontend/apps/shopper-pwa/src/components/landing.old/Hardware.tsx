import { useLang } from "../../i18n/LanguageProvider";

/** PTZ cameras and hardware requirements (4 cards). */
export function Hardware() {
  const { dict } = useLang();

  return (
    <div className="ang-hardware">
      <div className="ang-hardware-copy">
        <h3>{dict.hardware.heading}</h3>
        <p>{dict.hardware.body}</p>
      </div>
      <div className="ang-hardware-grid">
        {dict.hardware.cards.map((card) => (
          <div className="ang-hw-card" key={card.title}>
            <div className="ang-hw-card-title">{card.title}</div>
            <div className="ang-hw-card-body">{card.body}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
