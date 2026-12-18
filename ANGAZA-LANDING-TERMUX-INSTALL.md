# ANGAZA — Landing Page Final Package: Termux Installation & Merge Guide

This guide merges the frozen landing-page implementation into the existing
repository at `~/angaza-m1-review/angaza` **without deleting or overwriting any
unrelated work**. The merge is purely additive.

## 1. What this package adds — and what it never touches

`ANGAZA-LANDING-FINAL.zip` contains exactly:

| Path | Count | Nature |
|---|---|---|
| `frontend/` (new implementation: workspace files, source, tests, fonts, icons, `pnpm-lock.yaml`, docs) | 67 files | **All new** — none of these paths exists in the repository today |
| `DELIVERY-MANIFEST.md` | 1 file | Delivery inventory with per-file purpose and SHA-256 |
| `ANGAZA-LANDING-TERMUX-INSTALL.md` | 1 file | This guide |

It does **not** contain `node_modules/` or generated `dist/` files.

It does **not** touch: any backend file, the original landing-page export
(`Angaza landing page - Angaza — Landing page.html`), the eight existing
`frontend/**/.gitkeep` placeholders (they stay exactly as they are), any
branch, or any committed file. No step below commits, pushes, merges, resets,
or deletes anything.

## 2. Prerequisites (one-time)

```bash
pkg update && pkg upgrade
pkg install -y nodejs-lts git unzip
npm install -g pnpm@10        # lockfileVersion 9.0; pnpm 9 or 10+ works
```

The workspace requires **Node >= 20.19.0** (`nodejs-lts` on Termux satisfies
this; verify with `node --version`). If you prefer corepack:
`corepack enable && corepack prepare pnpm@10.15.0 --activate`.

## 3. Pre-merge checks

```bash
cd ~/angaza-m1-review/angaza
git status          # confirm your working tree state before starting
node --version      # must be >= 20.19.0
pnpm --version      # 9 or 10+
```

## 4. Copy the package into the repository root

```bash
termux-setup-storage          # once, if not already done
cp ~/storage/downloads/ANGAZA-LANDING-FINAL.zip ~/angaza-m1-review/angaza/
cd ~/angaza-m1-review/angaza
```

## 5. Inspect the package before extracting (recommended)

```bash
unzip -l ANGAZA-LANDING-FINAL.zip
```

Every entry starts with `frontend/`, plus the two `.md` documents at the top
level. There is no `node_modules/`, no `dist/`, and no path outside `frontend/`
except the two documents.

## 6. Extract — never overwriting anything

```bash
unzip -n ANGAZA-LANDING-FINAL.zip -d ~/angaza-m1-review/angaza
```

The `-n` flag means **never overwrite an existing file**: extraction only
creates files that do not exist yet. Since all 67 implementation files and the
two documents are new paths, everything is added and nothing is replaced.
(The pre-existing `frontend/**/.gitkeep` placeholders are not part of the ZIP
and are left untouched.)

## 7. Verify the merge (exact expected results)

```bash
cd ~/angaza-m1-review/angaza

git status --porcelain | grep -v '^??' | wc -l   # 0  → no tracked file modified or deleted
git diff                                        # empty
git status --porcelain | grep '^??' | wc -l      # 30 → 27 untracked frontend paths + 2 docs + the ZIP itself
                                                 # (29 if you move ANGAZA-LANDING-FINAL.zip out of the repo first)
sha256sum "Angaza landing page - Angaza — Landing page.html"
# 52b337d72496573fb65b07fb979cc3986b772d168abe030f7465f1b15333b45b  ← unchanged original
sha256sum ANGAZA-LANDING-FINAL.zip              # compare with the value in the delivery message
```

## 8. Install dependencies and run the full quality gate

```bash
cd ~/angaza-m1-review/angaza/frontend
pnpm install --frozen-lockfile

pnpm test        # → 39/39 tests passed
                  #   packages/api-client  5 passed (client.test.ts)
                  #   packages/shared     14 passed (money, i18n)
                  #   packages/ui          8 passed (primitives, shelf)
                  #   apps/shopper-pwa    12 passed (landing.test.tsx)

pnpm lint        # → no output, exit 0 (eslint . --max-warnings 0)

pnpm typecheck   # → all four projects: "Done"

pnpm build       # → vite build: ✓ built ... and three dist/ artifacts
```

## 9. Optional: local preview

```bash
cd ~/angaza-m1-review/angaza/frontend
pnpm dev         # Vite dev server; open http://localhost:5173 in your browser
```

The Swahili default is rendered first; the Kiswahili/English toggle in the top
navigation switches languages, and the original section anchors
(`#tatizo`, `#jinsi`, `#vifurushi`, `#mpango`, `#wasiliana`) keep working.

## 10. Committing — your decision, not part of this task

These steps leave everything **uncommitted**. When you decide to record the
merge, stage only the new paths:

```bash
cd ~/angaza-m1-review/angaza
git add frontend/ DELIVERY-MANIFEST.md ANGAZA-LANDING-TERMUX-INSTALL.md
git status        # confirm only additions before committing
```

## 11. Do not

- Do not run `rm -rf`, `git reset --hard`, `git checkout -- .`, or `git clean`
  anywhere in the repository to "clean up" — none is needed; the merge is additive.
- Do not delete or edit the original landing-page export or any backend file.
- Do not force-push or merge branches as part of this delivery.
