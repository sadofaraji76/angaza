import { useLang } from "../../i18n/LanguageProvider";
import { SectionLabel } from "@angaza/ui";

/** "JINSI" — Virtual Walk-In in four steps (HATUA 1–4). */
export function HowItWorks() {
  const { dict } = useLang();

  return (
    <>
      <div className="ang-section">
        <SectionLabel tone="light">{dict.how.label}</SectionLabel>
        <h2 className="ang-h2">{dict.how.heading}</h2>
        <div className="ang-steps">
          {dict.how.steps.map((step) => (
            <div className="ang-step" key={step.kicker}>
              <div className="ang-step-kicker">{step.kicker}</div>
              <h3 className="ang-step-title">{step.title}</h3>
              <p className="ang-step-body">{step.body}</p>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
