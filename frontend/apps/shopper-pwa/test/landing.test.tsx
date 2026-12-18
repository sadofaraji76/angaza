import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { App } from "../src/App";
import { LanguageProvider } from "../src/i18n/LanguageProvider";

function renderApp() {
  return render(
    <LanguageProvider>
      <App />
    </LanguageProvider>,
  );
}

/** Control language detection: localStorage state + jsdom's navigator.languages */
beforeEach(() => {
  localStorage.clear();
  Object.defineProperty(window.navigator, "languages", {
    value: ["sw-TZ", "sw"],
    configurable: true,
  });
});

afterEach(() => {
  cleanup();
});

describe("landing page — required content sections", () => {
  it("renders every required section in Swahili (default)", () => {
    renderApp();

    // 1. Hero + value proposition (approved Swahili headline)
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1.textContent).toContain("Tazama Bidhaa.");
    expect(h1.textContent).toContain("Nunua Moja kwa Moja.");
    expect(screen.getByText(/Angaza inawawezesha wateja/)).toBeTruthy();

    // 2. The online commerce problems (TATIZO, 3 cards)
    expect(screen.getByText("TATIZO")).toBeTruthy();
    expect(screen.getByText("Kukosekana kwa uaminifu")).toBeTruthy();
    expect(screen.getByText("Gharama kubwa za nguvu kazi")).toBeTruthy();
    expect(screen.getByText("Mvurugiko wa oda")).toBeTruthy();

    // 3. Virtual Walk-In explanation
    expect(screen.getByText(/Virtual Walk-In kwa hatua 4 rahisi/)).toBeTruthy();

    // 4. Four-step customer journey
    expect(screen.getByText("HATUA 1")).toBeTruthy();
    expect(screen.getByText("HATUA 4")).toBeTruthy();

    // 5. Operator console demonstration (clearly marked as a demo)
    expect(screen.getByText("Kituo cha Opereta")).toBeTruthy();
    expect(screen.getAllByText("MFANO").length).toBe(2);

    // 6. Customer cart demonstration
    expect(screen.getByText("Simu ya mteja")).toBeTruthy();
    expect(screen.getByText(/Kikapu kiko tupu/)).toBeTruthy();

    // 7. PTZ cameras and hardware requirements
    expect(screen.getByText("Kamera za IP PTZ (2–4)")).toBeTruthy();
    expect(screen.getByText("Kifaa cha Picker")).toBeTruthy();

    // 8. Starter / Growth / Enterprise pricing with the supplied figures
    expect(screen.getByText("VIFURUSHI")).toBeTruthy();
    expect(screen.getByText("150,000 – 250,000")).toBeTruthy();
    expect(screen.getByText("350,000 – 550,000")).toBeTruthy();
    expect(screen.getByText("Kuanzia 800,000")).toBeTruthy();
    expect(screen.getByText("KWA SUPERMARKET")).toBeTruthy();

    // 9. The 90-day implementation plan
    expect(screen.getByText("MPANGO WA SIKU 90")).toBeTruthy();
    expect(screen.getByText("MWEZI 1")).toBeTruthy();
    expect(screen.getByText("MWEZI 3")).toBeTruthy();

    // 10. Pilot recruitment and contact information
    expect(screen.getByText("Duka lako liwe la kwanza kwenye Angaza.")).toBeTruthy();
    expect(screen.getByText("WhatsApp +255 693 546 400")).toBeTruthy();
    expect(screen.getByText("Tuma barua pepe")).toBeTruthy();
  });

  it("keeps the original section anchors for deep links", () => {
    renderApp();
    const main = screen.getByRole("main");
    expect(main.querySelector("#tatizo")).toBeTruthy();
    expect(main.querySelector("#jinsi")).toBeTruthy();
    expect(main.querySelector("#vifurushi")).toBeTruthy();
    expect(main.querySelector("#mpango")).toBeTruthy();
    expect(main.querySelector("#wasiliana")).toBeTruthy();
  });

  it("links the real contact channels", () => {
    renderApp();
    const wa = screen.getAllByRole("link", { name: /whatsapp/i });
    for (const link of wa) {
      expect(link.getAttribute("href")).toBe("https://wa.me/255693546400");
    }
    const mail = screen.getByRole("link", { name: "Tuma barua pepe" });
    expect(mail.getAttribute("href")).toBe("mailto:safarigoglobal@gmail.com");
  });
});

describe("language switching", () => {
  it("defaults to Swahili and sets <html lang> and the official title", () => {
    renderApp();
    expect(document.documentElement.lang).toBe("sw");
    expect(document.title).toBe("Angaza — Tazama Bidhaa. Nunua Moja kwa Moja.");
  });

  it("starts in English when the visitor's browser is English (detection)", () => {
    Object.defineProperty(window.navigator, "languages", {
      value: ["en-GB", "en"],
      configurable: true,
    });
    renderApp();
    expect(document.documentElement.lang).toBe("en");
    expect(screen.getByRole("heading", { level: 1 }).textContent).toContain(
      "See Products.",
    );
  });

  it("switches every section to English with the official English headline", () => {
    renderApp();

    fireEvent.click(screen.getByRole("button", { name: "English" }));

    expect(document.documentElement.lang).toBe("en");
    expect(document.title).toBe("Angaza — See Products. Shop Live.");
    expect(screen.getByRole("heading", { level: 1 }).textContent).toContain(
      "See Products.",
    );
    expect(screen.getByText("THE PROBLEM")).toBeTruthy();
    expect(screen.getByText(/Virtual Walk-In in 4 easy steps/)).toBeTruthy();
    expect(screen.getByText("STEP 4")).toBeTruthy();
    expect(screen.getByText("Operator Console")).toBeTruthy();
    expect(screen.getByText("Customer phone")).toBeTruthy();
    expect(screen.getByText("PACKAGES")).toBeTruthy();
    expect(screen.getByText("150,000 – 250,000")).toBeTruthy(); // figures unchanged
    expect(screen.getByText("THE 90-DAY PLAN")).toBeTruthy();
    expect(screen.getByText("Let your store be the first on Angaza.")).toBeTruthy();
    expect(screen.getByText("Send an email")).toBeTruthy();

    // persisted choice
    expect(localStorage.getItem("angaza.lang")).toBe("en");
  });

  it("switches back to Swahili", () => {
    renderApp();
    fireEvent.click(screen.getByRole("button", { name: "English" }));
    fireEvent.click(screen.getByRole("button", { name: "Kiswahili" }));
    expect(screen.getByText("TATIZO")).toBeTruthy();
    expect(document.documentElement.lang).toBe("sw");
  });
});

describe("operator console + cart demonstration (interactive)", () => {
  // Pin buttons carry explicit aria-labels ("Pachika … kwenye oda"), which keep
  // them unambiguous against the shelf-preset buttons ("2 Mafuta & Sukari").
  const pinName = (product: string) => `Pachika ${product} kwenye oda`;

  it("pins products to the customer cart and counts them", () => {
    renderApp();

    fireEvent.click(screen.getByRole("button", { name: pinName("Mchele") }));

    // empty-state disappears, one row appears
    expect(screen.queryByText(/Kikapu kiko tupu/)).toBeNull();
    expect(screen.getByText("Bidhaa 1")).toBeTruthy();
    expect(screen.getByText("Mchele")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: pinName("Unga wa ngano") }));
    expect(screen.getByText("Bidhaa 2")).toBeTruthy();
  });

  it("caps the basket at 5 items, like the original demo script", () => {
    renderApp();
    // switch to the "Mafuta & Sukari" shelf, then pin Sugar 7 times
    const presets = screen.getByRole("group", { name: "Kituo cha Opereta" });
    fireEvent.click(within(presets).getByRole("button", { name: /Mafuta & Sukari/ }));

    const pin = screen.getByRole("button", { name: pinName("Sukari") });
    for (let i = 0; i < 7; i++) fireEvent.click(pin);
    expect(screen.getByText("Bidhaa 5")).toBeTruthy();
    expect(screen.queryByText("Bidhaa 6")).toBeNull();
  });

  it("clears the basket", () => {
    renderApp();
    fireEvent.click(screen.getByRole("button", { name: pinName("Mchele") }));
    fireEvent.click(screen.getByRole("button", { name: pinName("Unga wa ngano") }));
    fireEvent.click(screen.getByRole("button", { name: "Futa kikapu" }));
    expect(screen.getByText(/Kikapu kiko tupu/)).toBeTruthy();
  });

  it("switches shelf presets and updates the live feed label", () => {
    renderApp();

    const presets = screen.getByRole("group", { name: "Kituo cha Opereta" });
    fireEvent.click(within(presets).getByRole("button", { name: /Sabuni & Usafi/ }));

    expect(screen.getByText("Rafu 3 · Sabuni & Usafi")).toBeTruthy();
    // product pin buttons follow the active preset
    expect(screen.getByRole("button", { name: pinName("Dawa ya meno") })).toBeTruthy();
    expect(screen.queryByRole("button", { name: pinName("Mchele") })).toBeNull();
  });;;

  it("carries no order-creation affordance beyond the demo note (no live workflows)", () => {
    renderApp();
    // The demo states plainly that it creates no real order.
    expect(screen.getByText(/hautengenezi oda halisi/)).toBeTruthy();
    // DEMO chips mark console + cart panels.
    expect(screen.getAllByText("MFANO").length).toBeGreaterThanOrEqual(2);
  });
});
