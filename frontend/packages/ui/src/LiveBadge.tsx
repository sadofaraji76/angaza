import type { ReactNode } from "react";

export interface LiveBadgeProps {
  children: ReactNode;
}

/** Red "LIVE" badge used on the simulated camera feeds (approved design). */
export function LiveBadge({ children }: LiveBadgeProps) {
  return <span className="ang-live">{children}</span>;
}
