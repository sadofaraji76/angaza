import type { AnchorHTMLAttributes, ButtonHTMLAttributes, ReactNode } from "react";

type CommonVariantProps = {
  /**
   * "gold" (nav pill) · "hero" (hero primary) · "outline" (dark background)
   * "navy" (CTA section) · "lightOutline" (CTA section secondary)
   */
  variant?: "gold" | "hero" | "outline" | "navy" | "lightOutline";
  children: ReactNode;
};

export type PillLinkProps = CommonVariantProps & AnchorHTMLAttributes<HTMLAnchorElement>;

/** Pill-shaped link button (`.btn` on the approved page: nav, hero and CTA). */
export function PillLink({ variant = "gold", className = "", children, ...rest }: PillLinkProps) {
  return (
    <a className={`ang-btn ang-btn-${variant} ${className}`.trim()} {...rest}>
      {children}
    </a>
  );
}

export type PillButtonProps = CommonVariantProps & ButtonHTMLAttributes<HTMLButtonElement>;

/** Pill-shaped real button (used where an action, not navigation, happens). */
export function PillButton({
  variant = "gold",
  className = "",
  children,
  ...rest
}: PillButtonProps) {
  return (
    <button className={`ang-btn ang-btn-${variant} ${className}`.trim()} {...rest}>
      {children}
    </button>
  );
}
