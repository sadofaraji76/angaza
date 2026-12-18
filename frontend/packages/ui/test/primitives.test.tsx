import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { AngazaLogo, LiveBadge, PillLink, SectionLabel } from "../src";

describe("UI primitives", () => {
  it("renders the logo with the gold sun SVG", () => {
    const { container } = render(<AngazaLogo size={34} />);
    const svg = container.querySelector("svg");
    expect(svg).not.toBeNull();
    expect(svg?.getAttribute("aria-hidden")).toBe("true");
    expect(svg?.getAttribute("stroke")).toBe("#FFB020");
  });

  it("renders a LIVE badge with its content", () => {
    render(<LiveBadge>LIVE</LiveBadge>);
    expect(screen.getByText("LIVE")).toBeDefined();
  });

  it("renders pill links with variant classes and href", () => {
    render(
      <PillLink variant="gold" href="https://wa.me/255693546400">
        Omba Demo
      </PillLink>,
    );
    const link = screen.getByRole("link", { name: "Omba Demo" });
    expect(link.getAttribute("href")).toBe("https://wa.me/255693546400");
    expect(link.className).toContain("ang-btn-gold");
  });

  it("renders section labels in both tones", () => {
    const { rerender } = render(<SectionLabel tone="light">TATIZO</SectionLabel>);
    expect(screen.getByText("TATIZO").className).toContain("ang-section-label-light");
    rerender(<SectionLabel tone="dark">VIFURUSHI</SectionLabel>);
    expect(screen.getByText("VIFURUSHI").className).toContain("ang-section-label-dark");
  });
});
