import type { ReactNode } from "react";

export interface SectionLabelProps {
  children: ReactNode;
  /** "light" (gold on navy) or "dark" (brown on cream). */
  tone?: "light" | "dark";
}

/**
 * Small uppercase kicker above each section heading ("TATIZO", "VIFURUSHI",
 * …), exactly as on the approved page.
 */
export function SectionLabel({ children, tone = "light" }: SectionLabelProps) {
  return <div className={`ang-section-label ang-section-label-${tone}`}>{children}</div>;
}
