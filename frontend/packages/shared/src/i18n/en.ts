import type { Dictionary } from "./sw";

/**
 * English dictionary — mirrors the approved Swahili source 1:1 (the
 * `Dictionary` type enforces key parity at compile time; the runtime parity
 * test guards arrays that the type system does not pin, e.g. list lengths).
 *
 * Prices, figures, phone numbers, email addresses and product names are
 * preserved unchanged. The headline is the official approved English one:
 * "Angaza — See Products. Shop Live."
 */
export const en: Dictionary = {
  meta: {
    /** Official English headline (approved brand copy). */
    title: "Angaza — See Products. Shop Live.",
    description:
      "Angaza lets customers walk inside your store from their phone — Virtual Walk-In, one operator, PTZ cameras, and instant orders.",
  },

  brand: {
    name: "ANGAZA",
    tagline: "See the Shelf. Order Live.",
  },

  langSwitch: {
    label: "Switch language",
    sw: "Kiswahili",
    en: "English",
  },

  skipToContent: "Skip to content",

  nav: {
    problem: "The Problem",
    how: "How it works",
    packages: "Packages",
    plan: "The Plan",
    cta: "Request a Demo",
  },

  hero: {
    badge: "Pilot being prepared in Dar es Salaam · December 2026",
    /** Approved English headline; rendered on two lines, second line in gold. */
    titleTop: "See Products.",
    titleGold: "Shop Live.",
    body:
      "Angaza lets customers walk inside your store from their phone. One operator, PTZ cameras on the ceiling, and products land in an order basket instantly. The customer never has to come to the store.",
    ctaPrimary: "Request a demo on WhatsApp",
    ctaSecondary: "See packages",
    note:
      "See the Shelf. Order Live. · Payments stay on your own rails: Lipa Namba, bank, or pay on delivery/pickup.",
    phoneMock: {
      live: "LIVE",
      feed: "Shelf 2 · Oil & Sugar",
      orderTitle: "Your order",
      orderId: "ORD-0001",
      item1: "Cooking oil",
      item2: "Sugar",
      payButton: "Pay through the store",
      caption: "Customer screen example",
    },
  },

  benefits: [
    {
      title: "Full trust",
      body: "The customer sees the real product on the shelf. No misleading photos.",
    },
    {
      title: "One operator",
      body: "Serves many customers without anyone walking the store with a phone.",
    },
    {
      title: "Payments unchanged",
      body: "The store keeps its Lipa Namba, bank and COD. No escrow.",
    },
    {
      title: "Predictable pricing",
      body: "Transparent packages based on camera count and presets.",
    },
  ],

  problems: {
    label: "THE PROBLEM",
    heading: "Online sales get lost between the video and the DM.",
    cards: [
      {
        num: "01",
        title: "Lack of trust",
        body:
          "Customers are afraid to buy from photos. They suspect the real product is different, low quality, or past its date.",
      },
      {
        num: "02",
        title: "Heavy labour costs",
        body:
          "Answering customers one by one on WhatsApp, or sending a worker to walk the store with a phone, is exhausting and inefficient.",
      },
      {
        num: "03",
        title: "Order chaos",
        body:
          "Instagram and TikTok Live have no formal order system. The customer leaves the video for the DM, and many orders are lost.",
      },
    ],
  },

  how: {
    label: "THE SOLUTION",
    heading: "Virtual Walk-In in 4 easy steps.",
    steps: [
      {
        kicker: "STEP 1",
        title: "See the shelf",
        body:
          "The customer opens the store link on their phone. It is a light web app — no big download — with a Data Saver option.",
      },
      {
        kicker: "STEP 2",
        title: "One operator leads",
        body:
          "With quick buttons (Shelf Presets), the PTZ camera points at the right shelf and zooms in on the price or expiry date.",
      },
      {
        kicker: "STEP 3",
        title: "Instant order",
        body:
          "The operator taps “Pin to Order”. The product appears on the customer's phone with an Order ID and the running total.",
      },
      {
        kicker: "STEP 4",
        title: "Payment & packing",
        body:
          "The customer pays through the store's own channels. The Picker sees the confirmed order and packs it for pickup or delivery.",
      },
    ],
  },

  /**
   * Operator console + customer cart demonstration.
   * Purely illustrative — no live session, no authenticated workflow, no order
   * is created. Kept clearly separate from production app surfaces.
   */
  demo: {
    consoleTitle: "Operator Console",
    consoleHint: "Try it: pick a shelf, then tap a product to pin it",
    demoBadge: "DEMO",
    pinLabel: "Pin to Order:",
    pinAria: "Pin {name} to the order",
    live: "LIVE",
    phoneTitle: "Customer phone",
    orderId: "ORD-0001",
    emptyCart: "The basket is empty. Products you pin will appear here instantly.",
    itemCount: "{count} items",
    clear: "Clear basket",
    pay: "Pay: Lipa Namba · Bank · COD",
    feedLabel: "Shelf {k} · {name}",
    presets: [
      { k: "1", name: "Rice & Flour", items: ["Rice", "Wheat flour"] },
      { k: "2", name: "Oil & Sugar", items: ["Cooking oil", "Sugar"] },
      { k: "3", name: "Soap & Cleaning", items: ["Laundry soap", "Toothpaste"] },
      { k: "4", name: "Drinks", items: ["Bottled water", "Juice"] },
    ],
    demoNote: "This is an illustrative demo — it does not create a real order.",
  },

  hardware: {
    heading: "Little equipment. One store ready to go live.",
    body:
      "For a pilot store we need cameras, a stable connection and one operator desk.",
    cards: [
      {
        title: "IP PTZ cameras (2–4)",
        body: "10x–25x optical zoom, ONVIF/RTSP, PoE.",
      },
      {
        title: "Operator console",
        body: "16 GB RAM computer, 1080p+ screen, noise-cancelling headset.",
      },
      {
        title: "Network & power",
        body: "Fibre with 2–4 Mbps upload per camera, PoE switch and UPS.",
      },
      {
        title: "Picker device",
        body: "A tablet or ordinary phone to view confirmed orders.",
      },
    ],
  },

  pricing: {
    label: "PACKAGES",
    heading: "An open monthly fee, based on store size.",
    fromPrefix: "From ",
    body:
      "Estimated monthly fees, in TZS. New stores also pay a small one-off installation and training fee after the first trials.",
    unit: "TZS per month",
    plans: [
      {
        name: "Starter",
        priceMin: 150000,
        priceMax: 250000,
        badge: null,
        desc: "A mid-size store or a pilot store.",
        features: ["Up to 2 cameras", "Up to 15 presets"],
      },
      {
        name: "Growth",
        priceMin: 350000,
        priceMax: 550000,
        badge: "FOR SUPERMARKETS",
        desc: "A supermarket or showroom.",
        features: ["Up to 5 cameras", "Up to 40 presets"],
      },
      {
        name: "Enterprise",
        priceFrom: 800000,
        unitNote: "TZS per month, custom pricing",
        badge: null,
        desc: "Many branches or a mall.",
        features: ["6 cameras or more", "Unlimited presets"],
      },
    ],
    includes:
      "Every package includes the customer web app, the operator dashboard, Order IDs, Picker visibility, multistreaming to YouTube, Facebook and TikTok, and order summaries via WhatsApp.",
  },

  plan: {
    label: "THE 90-DAY PLAN",
    heading: "From idea to the first store selling live.",
    months: [
      {
        kicker: "MONTH 1",
        title: "Build & registration",
        items: [
          "BRELA and TAUSI registration",
          "Backend, operator dashboard and customer web app",
          "Agreements with 1–2 pilot stores",
        ],
      },
      {
        kicker: "MONTH 2",
        title: "Installation & trials",
        items: [
          "Mounting PTZ cameras and setting Shelf Presets",
          "Uploading the product catalogue",
          "Training the operator and gathering first customer feedback",
        ],
      },
      {
        kicker: "MONTH 3",
        title: "Evaluation & expansion",
        items: [
          "Fixing the pilot's gaps",
          "Case study of the first store's sales",
          "Signing up the first 5–10 paying stores",
        ],
      },
    ],
  },

  contact: {
    heading: "Let your store be the first on Angaza.",
    body:
      "We are looking for a pilot store in Dar es Salaam: supermarket, hardware, electrical goods or showroom. Let's start with a short audit visit to your store.",
    whatsapp: "WhatsApp +255 693 546 400",
    whatsappHref: "https://wa.me/255693546400",
    email: "Send an email",
    emailHref: "mailto:safarigoglobal@gmail.com",
  },

  footer: {
    role: "Sado Faraji, Founder · Dar es Salaam, Tanzania",
    contact: "safarigoglobal@gmail.com · sadofaraji.com",
  },
};
