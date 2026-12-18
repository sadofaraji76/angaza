/**
 * Swahili dictionary — the approved source copy.
 *
 * Every string is carried over verbatim from the supplied landing page
 * ("Angaza landing page - Angaza — Landing page.html", sections tatizo /
 * jinsi / vifurushi / mpango / wasiliana + hero and footer), except the hero
 * headline and document title, which use the official approved Swahili
 * headline: "Angaza — Tazama Bidhaa. Nunua Moja kwa Moja."
 * (The supplied page's headline was "Ona rafu. / Agiza mubashara.")
 */

export const sw = {
  meta: {
    /** Official Swahili headline (approved brand copy). */
    title: "Angaza — Tazama Bidhaa. Nunua Moja kwa Moja.",
    description:
      "Angaza inawawezesha wateja kutembea ndani ya duka lako kupitia simu — Virtual Walk-In, Opereta mmoja, kamera za PTZ, na oda papo hapo.",
  },

  brand: {
    name: "ANGAZA",
    tagline: "See the Shelf. Order Live.",
  },

  langSwitch: {
    label: "Badili lugha",
    sw: "Kiswahili",
    en: "English",
  },

  skipToContent: "Ruka hadi maudhui",

  nav: {
    problem: "Tatizo",
    how: "Jinsi inavyofanya kazi",
    packages: "Vifurushi",
    plan: "Mpango",
    cta: "Omba Demo",
  },

  hero: {
    badge: "Pilot inaandaliwa Dar es Salaam · Desemba 2026",
    /** Approved Swahili headline; rendered on two lines, second line in gold. */
    titleTop: "Tazama Bidhaa.",
    titleGold: "Nunua Moja kwa Moja.",
    body:
      "Angaza inawawezesha wateja kutembea ndani ya duka lako kupitia simu. Opereta mmoja, kamera za PTZ darini, na bidhaa zinaingia kwenye kikapu cha oda papo hapo. Mteja halazimiki kufika dukani.",
    ctaPrimary: "Omba Demo kwa WhatsApp",
    ctaSecondary: "Angalia vifurushi",
    note:
      "See the Shelf. Order Live. · Malipo yanabaki kwenye njia zako: Lipa Namba, benki, au pay on delivery/pickup.",
    phoneMock: {
      live: "LIVE",
      feed: "Rafu 2 · Mafuta & Sukari",
      orderTitle: "Oda yako",
      orderId: "ORD-0001",
      item1: "Mafuta ya kupikia",
      item2: "Sukari",
      payButton: "Lipa kupitia duka",
      caption: "Mfano wa skrini ya mteja",
    },
  },

  benefits: [
    {
      title: "Uaminifu kamili",
      body: "Mteja anaona bidhaa halisi rafuni. Hakuna picha za udanganyifu.",
    },
    {
      title: "Opereta mmoja",
      body: "Anahudumia wateja wengi bila mtu kutembea na simu dukani.",
    },
    {
      title: "Malipo hayabadiliki",
      body: "Duka linabaki na Lipa Namba, benki na COD zake. Hakuna escrow.",
    },
    {
      title: "Bei inayotabirika",
      body: "Vifurushi wazi kulingana na idadi ya kamera na presets.",
    },
  ],

  problems: {
    label: "TATIZO",
    heading: "Mauzo ya mtandaoni yanapotea kati ya video na DM.",
    cards: [
      {
        num: "01",
        title: "Kukosekana kwa uaminifu",
        body:
          "Wateja wanaogopa kununua kwa picha. Wanahofia bidhaa halisi ni tofauti, haina ubora, au imepitwa na muda.",
      },
      {
        num: "02",
        title: "Gharama kubwa za nguvu kazi",
        body:
          "Kujibu wateja mmoja mmoja WhatsApp, au kumtuma mfanyakazi atembee na simu dukani, kunachosha na hakuna ufanisi.",
      },
      {
        num: "03",
        title: "Mvurugiko wa oda",
        body:
          "Instagram na TikTok Live hazina mfumo rasmi wa oda. Mteja anaondoka kwenye video kwenda DM, na oda nyingi zinapotea.",
      },
    ],
  },

  how: {
    label: "SULUHISHO",
    heading: "Virtual Walk-In kwa hatua 4 rahisi.",
    steps: [
      {
        kicker: "HATUA 1",
        title: "Ona rafu",
        body:
          "Mteja anafungua link ya duka kwenye simu. Ni web app nyepesi, bila kupakua app kubwa, na ina chaguo la Data Saver.",
      },
      {
        kicker: "HATUA 2",
        title: "Opereta mmoja anaongoza",
        body:
          "Kwa vitufe vya mkato (Shelf Presets), kamera ya PTZ inaelekea rafu husika na ku-zoom hadi bei au tarehe ya mwisho.",
      },
      {
        kicker: "HATUA 3",
        title: "Oda ya papo hapo",
        body:
          "Opereta anabonyeza “Pin to Order”. Bidhaa inatokea kwenye simu ya mteja ikiwa na Order ID na jumla ya gharama.",
      },
      {
        kicker: "HATUA 4",
        title: "Malipo na ufungashaji",
        body:
          "Mteja analipa kwa njia za duka. Picker anaona oda iliyothibitishwa na kuifungasha kwa kuchukuliwa au kupelekwa.",
      },
    ],
  },

  /**
   * Operator console + customer cart demonstration.
   * Purely illustrative — no live session, no authenticated workflow, no order
   * is created. Kept clearly separate from production app surfaces.
   */
  demo: {
    consoleTitle: "Kituo cha Opereta",
    consoleHint: "Jaribu: chagua rafu, kisha bonyeza bidhaa ili kuipachika",
    demoBadge: "MFANO",
    pinLabel: "Pin to Order:",
    pinAria: "Pachika {name} kwenye oda",
    live: "LIVE",
    phoneTitle: "Simu ya mteja",
    orderId: "ORD-0001",
    emptyCart:
      "Kikapu kiko tupu. Bidhaa utakazopachika zitaonekana hapa mara moja.",
    itemCount: "Bidhaa {count}",
    clear: "Futa kikapu",
    pay: "Lipa: Lipa Namba · Benki · COD",
    feedLabel: "Rafu {k} · {name}",
    presets: [
      { k: "1", name: "Mchele & Unga", items: ["Mchele", "Unga wa ngano"] },
      { k: "2", name: "Mafuta & Sukari", items: ["Mafuta ya kupikia", "Sukari"] },
      { k: "3", name: "Sabuni & Usafi", items: ["Sabuni ya kufulia", "Dawa ya meno"] },
      { k: "4", name: "Vinywaji", items: ["Maji ya chupa", "Juisi"] },
    ],
    demoNote: "Huu ni mfano wa kufundisha — hautengenezi oda halisi.",
  },

  hardware: {
    heading: "Vifaa vichache. Duka moja tayari kwa live.",
    body:
      "Kwa duka la majaribio, tunahitaji kamera, mtandao imara na meza moja ya opereta.",
    cards: [
      {
        title: "Kamera za IP PTZ (2–4)",
        body: "Zoom ya macho 10x–25x, ONVIF/RTSP, PoE.",
      },
      {
        title: "Kituo cha opereta",
        body: "Kompyuta ya 16 GB RAM, skrini 1080p+, headset ya noise-canceling.",
      },
      {
        title: "Mtandao na umeme",
        body: "Fibre yenye upload ya 2–4 Mbps kwa kila kamera, PoE Switch na UPS.",
      },
      {
        title: "Kifaa cha Picker",
        body: "Tablet au simu ya kawaida ya kuona oda zilizothibitishwa.",
      },
    ],
  },

  pricing: {
    label: "VIFURUSHI",
    heading: "Ada ya mwezi iliyo wazi, kulingana na ukubwa wa duka.",
    fromPrefix: "Kuanzia ",
    body:
      "Makadirio ya ada kwa mwezi, kwa TZS. Maduka mapya hulipa pia ada ndogo ya mara moja ya ufungaji na mafunzo baada ya majaribio ya kwanza.",
    unit: "TZS kwa mwezi",
    plans: [
      {
        name: "Starter",
        priceMin: 150000,
        priceMax: 250000,
        badge: null,
        desc: "Duka la kati au duka la majaribio.",
        features: ["Hadi kamera 2", "Hadi presets 15"],
      },
      {
        name: "Growth",
        priceMin: 350000,
        priceMax: 550000,
        badge: "KWA SUPERMARKET",
        desc: "Supermarket au showroom.",
        features: ["Hadi kamera 5", "Hadi presets 40"],
      },
      {
        name: "Enterprise",
        priceFrom: 800000,
        unitNote: "TZS kwa mwezi, bei maalum",
        badge: null,
        desc: "Matawi mengi au mall.",
        features: ["Kamera 6 au zaidi", "Presets zisizo na kikomo"],
      },
    ],
    includes:
      "Kila kifurushi kinajumuisha web app ya mteja, dashibodi ya opereta, Order ID, mwonekano wa Picker, multistreaming kwenda YouTube, Facebook na TikTok, na muhtasari wa oda kwa WhatsApp.",
  },

  plan: {
    label: "MPANGO WA SIKU 90",
    heading: "Kutoka wazo hadi duka la kwanza likiuza live.",
    months: [
      {
        kicker: "MWEZI 1",
        title: "Ujenzi na usajili",
        items: [
          "Usajili wa BRELA na TAUSI",
          "Backend, dashibodi ya opereta na web app ya mteja",
          "Makubaliano na duka 1–2 la majaribio",
        ],
      },
      {
        kicker: "MWEZI 2",
        title: "Ufungaji na majaribio",
        items: [
          "Kufunga kamera za PTZ na kuseti Shelf Presets",
          "Kupakia catalog ya bidhaa",
          "Kumfundisha opereta na kupokea maoni ya wateja wa kwanza",
        ],
      },
      {
        kicker: "MWEZI 3",
        title: "Tathmini na upanuzi",
        items: [
          "Kurekebisha mapungufu ya pilot",
          "Case study ya mauzo ya duka la kwanza",
          "Kusajili maduka 5–10 ya kwanza kwa usajili wa kulipia",
        ],
      },
    ],
  },

  contact: {
    heading: "Duka lako liwe la kwanza kwenye Angaza.",
    body:
      "Tunatafuta duka la majaribio Dar es Salaam: supermarket, hardware, vifaa vya umeme au showroom. Tuanze na ziara fupi ya ukaguzi dukani kwako.",
    whatsapp: "WhatsApp +255 693 546 400",
    whatsappHref: "https://wa.me/255693546400",
    email: "Tuma barua pepe",
    emailHref: "mailto:safarigoglobal@gmail.com",
  },

  footer: {
    role: "Sado Faraji, Mwanzilishi · Dar es Salaam, Tanzania",
    contact: "safarigoglobal@gmail.com · sadofaraji.com",
  },
};

/**
 * Structural type of the Swahili dictionary. The English dictionary is
 * declared `Dictionary`, so any missing or extra key fails to compile.
 */
export type Dictionary = typeof sw;
