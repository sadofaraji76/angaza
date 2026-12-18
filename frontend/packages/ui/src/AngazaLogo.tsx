import type { CSSProperties } from "react";

export interface AngazaLogoProps {
  /** Pixel size of the square SVG (34 on the approved page). */
  size?: number;
  className?: string;
  style?: CSSProperties;
}

/**
 * The Angaza sun mark, carried over 1:1 from the approved landing page logo
 * SVG: a filled gold core with eight gold rays.
 */
export function AngazaLogo({ size = 34, className, style }: AngazaLogoProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 34 34"
      fill="none"
      stroke="#FFB020"
      strokeWidth="2.4"
      strokeLinecap="round"
      aria-hidden="true"
      className={className}
      style={style}
    >
      <circle cx="17" cy="17" r="6" fill="#FFB020" />
      <path d="M17 3v4M17 27v4M3 17h4M27 17h4M7.1 7.1l2.8 2.8M24.1 24.1l2.8 2.8M7.1 26.9l2.8-2.8M24.1 9.9l2.8-2.8" />
    </svg>
  );
}
