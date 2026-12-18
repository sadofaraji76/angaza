# ANGAZA — Landing Page Final Delivery Manifest

**Package:** `ANGAZA-LANDING-FINAL.zip` · **Date:** 2026-12-18 · **State:** final freeze

## 1. Package summary

| Item | Value |
|---|---|
| Workspace | pnpm monorepo, 4 active projects (`apps/shopper-pwa`, `packages/shared`, `packages/ui`, `packages/api-client`) |
| Implementation files delivered | 67 (all new, all under `frontend/`) |
| Package documents | 2 (`DELIVERY-MANIFEST.md`, `ANGAZA-LANDING-TERMUX-INSTALL.md`) |
| Excluded | `node_modules/`, generated `dist/`, vitest caches, and the 8 pre-existing `frontend/**/.gitkeep` placeholders (already present in the target repository) |
| Install instructions | `ANGAZA-LANDING-TERMUX-INSTALL.md` (merge is additive; nothing existing is modified or deleted) |

## 2. Final freeze correction (the only change in this delivery cycle)

| File | Change |
|---|---|
| `packages/shared/src/i18n/sw.ts` | `demoNote` corrected: "Hu ni mfano wa kufundisha — haitengenezi oda halisi." → **"Huu ni mfano wa kufundisha — hautengenezi oda halisi."** English equivalent preserved unchanged ("This is an illustrative demo — it does not create a real order.") |
| `apps/shopper-pwa/test/landing.test.tsx` | Demo-note assertion updated to the corrected spelling |

No other source file, design decision, price, contact detail or headline changed
in this freeze. All supplied original copy remains verbatim.

## 3. Verification record (re-run after the correction, 2026-12-18)

| Gate | Command | Result |
|---|---|---|
| Tests | `corepack pnpm -r --workspace-concurrency=1 test` | **39/39 passed** (api-client 5, shared 14, ui 8, shopper-pwa 12) |
| Lint | `corepack pnpm lint` (eslint . --max-warnings 0) | **0 errors, 0 warnings** (exit 0) |
| Typecheck | `corepack pnpm -r typecheck` | **4/4 projects Done** (exit 0) |
| Production build | `corepack pnpm build` | **success** — vite 7, 56 modules, `dist/index.html` 1.21 kB, CSS 13.46 kB, JS 250.38 kB (gzip 78.05 kB) |
| Environment | — | Node v24.23.0 · pnpm 12.30.1 (corepack) · lockfileVersion 9.0 |
| Original source preserved | `sha256sum` both copies + `git diff HEAD` | **byte-for-byte identical**, SHA-256 `52b337d72496573fb65b07fb979cc3986b772d168abe030f7465f1b15333b45b`, 0-line diff vs HEAD |
| Repository state | `git status` | 0 tracked changes, 0 deletions, 0 commits added (HEAD `73dcf3e`) |

## 4. Delivered files

Checksums are computed over the exact bytes inside this package.


### Workspace root (frontend/)

| # | File | Purpose | Bytes | SHA-256 |
|---|---|---|---|---|
| 1 | `frontend/package.json` | Workspace root: shared scripts (dev/build/lint/typecheck/test) and dependency configuration | 830 | `d1cfa8aecd6bcee7525fcffccc0018e8e08930c7749f35b9d9806db2214787a6` |
| 2 | `frontend/pnpm-workspace.yaml` | Workspace definition: apps/* and packages/* projects | 144 | `8db61ef0479c7f8b542569905761fe55f42e73138cccec313f376bd5ad563f66` |
| 3 | `frontend/pnpm-lock.yaml` | Lockfile (lockfileVersion 9.0) for reproducible installs | 96095 | `fcc32898a999afb7db58b8d809eaf273f936959bd3fab80096112e7babd39846` |
| 4 | `frontend/eslint.config.js` | Shared ESLint configuration for every workspace project | 1093 | `8a370d1be27ec8ae7af7a5037314633543ab1f754b9b86aedfa302e02babf2be` |

### apps/shopper-pwa — landing page application

| # | File | Purpose | Bytes | SHA-256 |
|---|---|---|---|---|
| 5 | `frontend/apps/shopper-pwa/index.html` | Vite HTML entry point: Swahili-default metadata and official approved headline | 1112 | `592b08f2bb522ab780001cc5ceacb9dffdee371fae76b770def2b8f57e3ab8d6` |
| 6 | `frontend/apps/shopper-pwa/landing-source/README.md` | Provenance note for the archived supplied landing-page export | 1457 | `156c7a1cfeb93f5582b170562c6f368a0464c12a2780524dd41f240125480ddd` |
| 7 | `frontend/apps/shopper-pwa/landing-source/index.supplied-landing-2026-12-18.html` | Byte-identical archive of the supplied landing-page export (SHA-256 52b337d7…) | 562100 | `52b337d72496573fb65b07fb979cc3986b772d168abe030f7465f1b15333b45b` |
| 8 | `frontend/apps/shopper-pwa/package.json` | Shopper PWA package manifest (dependencies, scripts: dev/build/test/typecheck/lint) | 863 | `503768a6c4279d7efb93e25e76fb353b0b38e05ed4f23c3052551b47a4957b50` |
| 9 | `frontend/apps/shopper-pwa/public/favicon.svg` | Favicon: Angaza sun mark | 373 | `2c9aeb3b4189398ba3e115529a3b6a5e45c0e44ba5adb8664cd6c82092fa383c` |
| 10 | `frontend/apps/shopper-pwa/public/fonts/BricolageGrotesque-latin.woff2` | Self-hosted display typeface (latin variable subset) | 77280 | `7f7c2ed04436c9404a4fcfc61fa6ac600ba2adc2113045b64d2fcb575807d8e8` |
| 11 | `frontend/apps/shopper-pwa/public/fonts/Inter-latin.woff2` | Self-hosted UI typeface (latin variable subset) | 48260 | `b7d69bafd0704aab5f420a560e89d7d1d9794670d298c0f9c643313cc15fbe38` |
| 12 | `frontend/apps/shopper-pwa/public/icons/icon-192.png` | PWA icon, 192 px | 1416 | `e8469c971f32cecda5fe6e3e1e35d047f412f0417b598b8d56238c01b8408251` |
| 13 | `frontend/apps/shopper-pwa/public/icons/icon-512.png` | PWA icon, 512 px | 4883 | `ecdcf68154d06bb1f398309ab6c7b31ef73a1f97096d098c7966c466391f5dc7` |
| 14 | `frontend/apps/shopper-pwa/public/manifest.webmanifest` | PWA manifest: name, icons, theme colour | 619 | `37657a42dadb4d7e199df03095d9a1510b5319ca4079712f7a00106d322536e5` |
| 15 | `frontend/apps/shopper-pwa/src/App.tsx` | Landing page composition: all sections in the original order | 1888 | `b9970c083c03700764a02c829aa887c00860ffa0f2d808a5d710ff22712dd7b7` |
| 16 | `frontend/apps/shopper-pwa/src/components/landing/BenefitsStrip.tsx` | Trust strip: four benefit cards under the hero | 2382 | `687461d6d37e62d3ad4bf58d362dd7cc6e6f5abd6cd6ad4ae33880a772750998` |
| 17 | `frontend/apps/shopper-pwa/src/components/landing/ContactCta.tsx` | Wasiliana section: WhatsApp and email CTAs | 914 | `d206b06810f96731247b09822fe0ad2cf73d6ee377c5397260fcdc4e5107c80f` |
| 18 | `frontend/apps/shopper-pwa/src/components/landing/Hardware.tsx` | Vifaa section: pilot hardware requirements | 684 | `9cdd1d16629e803993a9ef4296809721f8fd1820e25c2e4cb41ad3c6afc531bc` |
| 19 | `frontend/apps/shopper-pwa/src/components/landing/HeaderNav.tsx` | Sticky navigation: section anchors, language toggle, WhatsApp CTA | 1084 | `f0bbb0ceabc1dccdb9cbc2de397c618bc96da5554fb49cdf34ecdf46603554f2` |
| 20 | `frontend/apps/shopper-pwa/src/components/landing/Hero.tsx` | Hero: approved headline, supplied body copy, CTAs and phone mock | 2846 | `fcccc4a2632694153e179eafcb7ae33694630e4c084fd5c05ee0942b72da04b1` |
| 21 | `frontend/apps/shopper-pwa/src/components/landing/HowItWorks.tsx` | Jinsi section: four-step Virtual Walk-In | 801 | `7af50334e0dfda171ccc094dd215176f300303fb8d73d229f833c049454b4e7d` |
| 22 | `frontend/apps/shopper-pwa/src/components/landing/LanguageToggle.tsx` | Kiswahili/English switch buttons | 832 | `fa158506e43f98dd7db8be3a2af7a5193d1e8e6ca6ac48ab2b400c8bfbad6311` |
| 23 | `frontend/apps/shopper-pwa/src/components/landing/OperatorConsoleDemo.tsx` | Interactive operator-console demo: presets, pin-to-order, 5-item cap, DEMO chip | 4428 | `3ce47c8de3d6f8d1e04dbb53927220781e216411ed6649ca8ff3e26d8159b929` |
| 24 | `frontend/apps/shopper-pwa/src/components/landing/Plan90.tsx` | Mpango wa Siku 90: three-month rollout plan | 1046 | `6ae059831241c606fd1dcbad5344cc1f9cceadac1a77ab68dc5fc8cca784950d` |
| 25 | `frontend/apps/shopper-pwa/src/components/landing/Pricing.tsx` | Vifurushi section: Starter/Growth/Enterprise monthly pricing | 2182 | `83a5f6221118fbefca8956f0fa3d997f486ff3c772188d016ebe7c53db620ce1` |
| 26 | `frontend/apps/shopper-pwa/src/components/landing/Problems.tsx` | Tatizo section: three numbered problem cards | 919 | `faefbdb82267c549fad50091376e982ecd9717d231ab62ecfeb7adf0cad1b529` |
| 27 | `frontend/apps/shopper-pwa/src/components/landing/ShelfView.tsx` | Simulated shelf feed panel for the console demonstration | 1009 | `7f6afd08232b7c72ed5789116ca13b55a562791cd15959e504cc72280076d0e2` |
| 28 | `frontend/apps/shopper-pwa/src/components/landing/SiteFooter.tsx` | Footer: founder role line and contact line | 620 | `d7ac98e94667a056b54d3bf3fa29d7cdab6b03029e9e07ea27f753e1020bc76e` |
| 29 | `frontend/apps/shopper-pwa/src/i18n/LanguageProvider.tsx` | Language context: browser detection, localStorage persistence, html lang/title sync | 2056 | `028967f97f2009154da193d2e98a972a4a3c457fab38d31fdcd06115e7dfa798` |
| 30 | `frontend/apps/shopper-pwa/src/lib/api.ts` | Backend client factory (unused by the landing page; reserved for Phase 2 workflows) | 997 | `2667e29ffcb3aa649acfe6ea853810f9d3571dd31aec65dea7a2136255fc00da` |
| 31 | `frontend/apps/shopper-pwa/src/main.tsx` | React 19 bootstrap: StrictMode and LanguageProvider wiring | 427 | `9e2d1e44185e24702357082a5016b82f6d16368f783a99094d6bdb22af96ffc0` |
| 32 | `frontend/apps/shopper-pwa/src/styles/landing.css` | Design-system CSS reconstruction: tokens, sections, responsive rules | 19439 | `a056c13817fb74926e48db376dba9ec7e134e455f47d3af080248633a168e7b0` |
| 33 | `frontend/apps/shopper-pwa/src/vite-env.d.ts` | Vite client type declarations | 38 | `65996936fbb042915f7b74a200fcdde7e410f32a669b1ab9597cfaa4b0faddb5` |
| 34 | `frontend/apps/shopper-pwa/test/landing.test.tsx` | 12 tests: sections, anchors, contacts, language switching, demo behaviour | 8778 | `12ddb825cc5a81554afee44847100867d86a2719b640f71ffa3da707ba8ad632` |
| 35 | `frontend/apps/shopper-pwa/tsconfig.json` | Strict TypeScript configuration for the shopper app | 553 | `13da53cf368715b7f8da406ed4b22e9f23898006e69b010e88d7487a9d8bd4f2` |
| 36 | `frontend/apps/shopper-pwa/vite.config.ts` | Vite config: React plugin, workspace source aliasing, vitest jsdom setup | 677 | `133f77ae127dd558052346b7d8e552145cbaea8b0ddb0c926a337f839c9aa834` |

### packages/shared — bilingual copy and money

| # | File | Purpose | Bytes | SHA-256 |
|---|---|---|---|---|
| 37 | `frontend/packages/shared/package.json` | Shared package manifest | 497 | `ae31cf61dfe93362671a20b6b4515ec853ea7f281b9d203d4d0e7bac38d50764` |
| 38 | `frontend/packages/shared/src/i18n/core.ts` | Language type, dictionary contract, detection/persistence helpers | 2203 | `ea06f17bdd6d56c16ebd2bc8ab5eb5c117af1df4e7850e0201c2e1163db84bc2` |
| 39 | `frontend/packages/shared/src/i18n/en.ts` | English dictionary: full mirror, structurally typed against the Swahili dictionary | 8918 | `a6d0c28a268066ae56c04669539dcf57bd8457016565997710edda7f25a6d2ba` |
| 40 | `frontend/packages/shared/src/i18n/index.ts` | i18n re-exports | 244 | `24824217ad09b2a5900135aee9e01981c47360430ab9fb9ac857b8bbee0d2dce` |
| 41 | `frontend/packages/shared/src/i18n/sw.ts` | Swahili dictionary: approved copy (demoNote spelling corrected in the final freeze) | 9190 | `cc9dfdd083792471fc85818fba68e18417e51ab7550b4313536d342d776668c8` |
| 42 | `frontend/packages/shared/src/index.ts` | Package entry: re-exports i18n and money | 49 | `72f6203994e15a7baa52f6a1d1888fad7550077c63430575fc7a5894311f86cf` |
| 43 | `frontend/packages/shared/src/money.ts` | TZS money formatting helpers | 843 | `6a208112a75d7f23da2e500df854db73e36ac980e3f8e0bbbfd9fe213aef6e3c` |
| 44 | `frontend/packages/shared/test/i18n.test.ts` | 11 tests: dictionary key parity and language helpers | 4622 | `b6de3e4fac54a18fd65e26b0bf39535682e3a404f71ed7474f114fe3a48ed6b8` |
| 45 | `frontend/packages/shared/test/money.test.ts` | 3 tests: money formatting | 778 | `00cc8f11b70a3093c5a7402064390228796dc5bea2c7618f1b070ee65b09647b` |
| 46 | `frontend/packages/shared/tsconfig.json` | Strict TypeScript configuration for shared | 444 | `c67797938a02deb30f5f5b033cf7c124a4c5a648f2aee742a6df34906f46f74b` |

### packages/ui — design-system primitives

| # | File | Purpose | Bytes | SHA-256 |
|---|---|---|---|---|
| 47 | `frontend/packages/ui/package.json` | UI package manifest | 732 | `ed39bb2b7a5b0dd5f51e1f255ad20fa1e6e8d012e68e5aef5de573789d92ef0e` |
| 48 | `frontend/packages/ui/src/AngazaLogo.tsx` | Brand sun-mark logo component | 872 | `3531d3b65a1801693005e207ad6b9812c6233d40ac67735630413731a9700f69` |
| 49 | `frontend/packages/ui/src/LiveBadge.tsx` | LIVE badge component | 294 | `a24dd8d0451028e6c7ee83288c42f10f2d9124e715f8b3cda9cff74b7a21a1a3` |
| 50 | `frontend/packages/ui/src/Pill.tsx` | Pill/badge primitive | 1178 | `088a0080b3f5d7e9ede8545a5e3c20d2954e31f431c04a90b7eb429e8dfe1c3d` |
| 51 | `frontend/packages/ui/src/SectionLabel.tsx` | Section label primitive | 490 | `d688527723ed74d6c20315e210136d0fe550e06714056bd64a19714ac1369573` |
| 52 | `frontend/packages/ui/src/index.ts` | Package entry: re-exports primitives and tokens | 561 | `1191a57f01b0b0e14353ec609aeb1a410fcf0d9bc505d05be1ad9b4607455fb4` |
| 53 | `frontend/packages/ui/src/shelf.ts` | Shelf preset logic for the console demonstration | 909 | `f7f99238a6ff81b7bbe2fff0c7c59d995e1a4d0029b7a2e6ba35f3cb33cdb713` |
| 54 | `frontend/packages/ui/src/tokens.ts` | Design tokens (colour, spacing) shared with the CSS layer | 1371 | `9d03def12d5820e4ee11136b192d024a64f8ef88b77989202e4639e062859ec7` |
| 55 | `frontend/packages/ui/test/primitives.test.tsx` | 4 tests: UI primitives render | 1459 | `826afa82a75881e2077385aaab2c4d6d498cdd02a84223754940d1ab30124242` |
| 56 | `frontend/packages/ui/test/shelf.test.ts` | 4 tests: shelf preset logic | 1131 | `ed43be3ac29fffe3b1cef2035022dafe2c82b0a9d5c83e3df7dbff03db98ea7a` |
| 57 | `frontend/packages/ui/tsconfig.json` | Strict TypeScript configuration for ui | 484 | `825f3183e781c5542174f9e73493bd9a2bda1b833f9e9b5e84ec9fb5dde34f17` |
| 58 | `frontend/packages/ui/vitest.config.ts` | jsdom environment setup for UI tests | 122 | `0a14425b633036d289441bd102de98c5ad088c781f0110bb825594b1b5dcba87` |

### packages/api-client — typed backend client (unused by the landing page)

| # | File | Purpose | Bytes | SHA-256 |
|---|---|---|---|---|
| 59 | `frontend/packages/api-client/README.md` | Client scope note: generated from the live OpenAPI schema, unused by the landing page | 1728 | `1b59c3543e1d29a923559ce66f29146e1fc16f252b8bd557dea78b34d651fb0a` |
| 60 | `frontend/packages/api-client/openapi/openapi.json` | OpenAPI schema of the verified backend (14 paths: health, auth, staff admin/camera) | 30231 | `5de4db0517d64d24d20423a68fc60ba07cd151d1df2eabc245539a7d194794ae` |
| 61 | `frontend/packages/api-client/package.json` | API client package manifest | 460 | `b593dec3d9c5648321116a603d3c650e9b7fd16db1d273cf896d7ffa21cc73ca` |
| 62 | `frontend/packages/api-client/src/client.ts` | AngazaClient fetch wrapper with error handling | 3890 | `a24c2539a3f060446dbd426b96da86fed922f8ae38cd5c6dd1cbd0b81eac0d2e` |
| 63 | `frontend/packages/api-client/src/endpoints.ts` | Typed endpoint methods | 4193 | `c7cc0344fc9e409cb4638b2b9d6f9b29b264124300e3bda6df495712bee629e3` |
| 64 | `frontend/packages/api-client/src/index.ts` | Package entry: client, endpoints and types | 169 | `170e448f19dd223e9e9597437507cb7202675bc9cf79d6a01c76c9a6b56df1b7` |
| 65 | `frontend/packages/api-client/src/types.ts` | Request/response types | 4005 | `1db28f021d03aef6ab6bc096f0fe6f2e28b5ee1a5e7e87bab6728373bff3ef6c` |
| 66 | `frontend/packages/api-client/test/client.test.ts` | 5 tests: client behaviour against mocked fetch | 3581 | `52e6ecca0cee6d92d856f8e92ce4fbc67a3f0a047af1bb3a1d48b587effd3213` |
| 67 | `frontend/packages/api-client/tsconfig.json` | Strict TypeScript configuration for api-client | 444 | `c67797938a02deb30f5f5b033cf7c124a4c5a648f2aee742a6df34906f46f74b` |

### Package documents

| # | File | Purpose | Bytes | SHA-256 |
|---|---|---|---|---|
| 68 | `ANGAZA-LANDING-TERMUX-INSTALL.md` | Exact Termux installation and merge instructions for ~/angaza-m1-review/angaza | 5138 | `2d02ffa0366f0d4f7d43daacbe4cf8c92d6e43856e027fd2feb3ac12e765481a` |
| — | `DELIVERY-MANIFEST.md` | This inventory | — | *(self-referential; excluded)* |

## 5. Notes

- The SHA-256 of `ANGAZA-LANDING-FINAL.zip` itself cannot be embedded here (it
  would change this file); it is quoted in the delivery message and can be
  recomputed with `sha256sum ANGAZA-LANDING-FINAL.zip`.
- The pre-existing `frontend/**/.gitkeep` placeholders are not part of this
  package; they already exist in the target repository and are left untouched by
  the merge (`unzip -n` never overwrites).
- `dist/` is intentionally absent: rebuild it locally with `pnpm build` after
  `pnpm install --frozen-lockfile`.

