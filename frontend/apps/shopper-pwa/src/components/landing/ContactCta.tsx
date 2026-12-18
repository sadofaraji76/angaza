import { useLang } from "../../i18n/LanguageProvider";
import { PillLink } from "@angaza/ui";

/** "WASILIANA" — pilot recruitment CTA with the real contact channels. */
export function ContactCta() {
  const { dict } = useLang();

  return (
    <section id="wasiliana" className="ang-cta" aria-labelledby="wasiliana-h">
      <div className="ang-cta-inner">
        <div className="ang-cta-copy">
          <h2 className="ang-h2 ang-h2-cta" id="wasiliana-h">
            {dict.contact.heading}
          </h2>
          <p>{dict.contact.body}</p>
        </div>
        <div className="ang-cta-actions">
          <PillLink variant="navy" href={dict.contact.whatsappHref}>
            {dict.contact.whatsapp}
          </PillLink>
          <PillLink variant="lightOutline" href={dict.contact.emailHref}>
            {dict.contact.email}
          </PillLink>
        </div>
      </div>
    </section>
  );
}
