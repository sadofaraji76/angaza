# Landing source (preserved)

This directory preserves the supplied landing page exactly as delivered, as
required by the integration change-control rules ("Preserve the supplied
source HTML and its backup. Do not delete existing files.").

- `index.supplied-landing-2026-12-18.html` — byte-for-byte copy of
  `Angaza landing page - Angaza — Landing page.html` (562,100 bytes) at the
  repository root. It is the approved visual and content reference for the
  React reconstruction in `src/`.

## Provenance notes (repository state at integration time)

- The supplied file was found at the **repository root**, not at
  `frontend/apps/shopper-pwa/index.html` as the task description stated.
  `apps/shopper-pwa` contained only a `.gitkeep` placeholder — the frontend
  monorepo (React 19 + TypeScript + Vite) did not exist yet and was scaffolded
  as part of this integration, following the documented architecture
  (ARCHITECTURE.md §3, README "Technology foundation (planned)").
- `index.before-new-landing-20261219.html` (the referenced backup of the
  "previous version") does **not exist** anywhere in the repository or its git
  history, so no such file is fabricated here.
- `index.html` at the app root is the Vite entry point for the React
  application; it is not a copy of the supplied static export. The supplied
  export is self-contained (embedded React runtime, fonts and a `__bundler`
  manifest) and cannot serve as the Vite entry.
