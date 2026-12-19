# ANGaza Stage 0 — Acceptance Evidence

Date: 2026-12-19

## Latest local test evidence

- Pytest: 119 passed.
- Overall coverage: 92.22%.
- Camera routes: 98.0%.
- Camera modules: 95.8%.
- Camera provider factory: 100%.
- Mypy: no issues in 37 source files.
- Migration roundtrip: previously reported successful.

## Stage 0 changes prepared

- Camera service tests use the specific NotFoundError exception.
- Ruff separated into an optional lint dependency group to avoid
  Rust compilation during Termux dev installation.
- Mypy constrained to the tested 1.x release family.
- Makefile CI target added.
- GitHub Actions PostgreSQL workflow added.

## Verification still required

- Re-run Ruff locally.
- Verify fresh `pip install -e ".[dev]"` in a new virtual environment.
- Verify `make ci` locally.
- Verify GitHub Actions workflow on GitHub.
- Verify documentation synchronization against the final CI results.

## Status

NOT YET ACCEPTED.

The local test and coverage results are recorded, but final acceptance
requires successful execution of the remaining gates and GitHub Actions.
No commit or push has been performed.
