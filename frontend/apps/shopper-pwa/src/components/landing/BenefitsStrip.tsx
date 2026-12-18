import { useLang } from "../../i18n/LanguageProvider";

/** The four benefit items below the hero, with the original SVG icons. */

function TrustIcon() {
  return (
    <svg
      width="28"
      height="28"
      viewBox="0 0 28 28"
      fill="none"
      stroke="#FFB020"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className="ang-benefit-icon"
    >
      <path d="M2 14s4.5-8 12-8 12 8 12 8-4.5 8-12 8S2 14 2 14z" />
      <circle cx="14" cy="14" r="3.5" />
    </svg>
  );
}

function OperatorIcon() {
  return (
    <svg
      width="28"
      height="28"
      viewBox="0 0 28 28"
      fill="none"
      stroke="#FFB020"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className="ang-benefit-icon"
    >
      <circle cx="14" cy="9" r="4" />
      <path d="M5 24c0-5 4-8 9-8s9 3 9 8" />
    </svg>
  );
}

function PaymentsIcon() {
  return (
    <svg
      width="28"
      height="28"
      viewBox="0 0 28 28"
      fill="none"
      stroke="#FFB020"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className="ang-benefit-icon"
    >
      <rect x="3" y="7" width="22" height="15" rx="3" />
      <path d="M3 12h22M8 18h5" />
    </svg>
  );
}

function PricingIcon() {
  return (
    <svg
      width="28"
      height="28"
      viewBox="0 0 28 28"
      fill="none"
      stroke="#FFB020"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className="ang-benefit-icon"
    >
      <path d="M4 4h10l10 10-10 10L4 14z" />
      <circle cx="10" cy="10" r="1.5" />
    </svg>
  );
}

const icons = [TrustIcon, OperatorIcon, PaymentsIcon, PricingIcon];

export function BenefitsStrip() {
  const { dict } = useLang();

  return (
    <div className="ang-container">
      <div className="ang-benefits">
        {dict.benefits.map((b, i) => {
          const Icon = icons[i];
          return (
            <div className="ang-benefit" key={b.title}>
              <Icon />
              <div>
                <div className="ang-benefit-title">{b.title}</div>
                <div className="ang-benefit-body">{b.body}</div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
