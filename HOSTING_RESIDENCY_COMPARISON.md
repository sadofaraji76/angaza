# HOSTING_RESIDENCY_COMPARISON.md — D-3 Decision Input

Version 0.2.0 · 2026-12-17 · Status: **OPEN DECISION — no provider or region selected** (review §3 D-3)

Purpose: prepare the hosting/data-residency comparison across the review's
eight axes, and confirm the architecture stays portable so the decision can
be made later **without redesign** (NFR-13). Facts verified December 2026
(sources §6); prices are indicative and must be re-quoted at decision time.
Cost arithmetic: `scripts/angaza_cost_models.py` (egress model) and
estimates below are order-of-magnitude, labeled as such.

## 1. Decision axes (review §3 D-3)

Latency for Tanzanian customers/stores · hosting & DB cost · availability &
reliability · backup/DR · data residency & cross-border processing · PDPA
considerations · operational support · scaling options.

## 2. Candidate options

| # | Option | Summary |
| --- | --- | --- |
| H1 | **Hyperscaler: AWS af-south-1 (Cape Town)** | Nearest AWS region to Tanzania (3 AZs); mature managed Postgres (RDS), object storage; premium egress pricing |
| H2 | **Hyperscaler: Azure South Africa North (Johannesburg)** | 3 AZs; mature managed Postgres; comparable hyperscaler profile to H1 |
| H3 | **Value cloud: DigitalOcean / Hetzner-style VPS + self-managed Postgres** | Flat, bandwidth-inclusive pricing (Hetzner-style ~20 TB included per server); more self-ops; Hetzner has no African locations (EU/US) — DigitalOcean similar (no Africa region) |
| H4 | **In-country / in-region Tanzanian hosting** | Data locality inside Tanzania (PDPA-friendliest on paper); smallest provider ecosystem, least managed-service depth; carrier-grade reliability varies |

(East-Africa hyperscaler regions — e.g., the Microsoft/G42 Nairobi
initiative — remain **planned/unavailable or stalled per 2026 reporting**,
so they are noted as future re-evaluation triggers, not MVP candidates.)

## 3. Comparison across the eight axes

| Axis | H1 AWS Cape Town | H2 Azure Johannesburg | H3 Value cloud (EU/US VPS) | H4 Tanzanian hosting |
| --- | --- | --- | --- | --- |
| **Latency from TZ** | ~50–90 ms typical for East Africa to South Africa; Tanzania's international traffic exits via Dar es Salaam subsea cables (EASSy, SEACOM, 2Africa) | Similar order (~50–90 ms Johannesburg) | ~200–350 ms (EU) — noticeable but workable for API; worse for media | Lowest within-country (~5–30 ms domestically where backhaul is good) |
| **Hosting & DB cost (MVP profile: 2 app replicas, Postgres, Redis, ~250 GB DB, ~1–2 TB/mo egress)** | Indicative ~$250–450/mo (2× small VMs, managed PG, egress ~$0.09/GB after free tier) — **estimate** | Indicative similar ~$250–450/mo — **estimate** | Indicative ~$60–150/mo (2–3 flat VMs incl. bandwidth, self-managed PG with backup sidecar) — **estimate** | Indicative ~$100–400/mo depending on provider tier — **estimate, wide variance** |
| **Availability & reliability** | 3 AZs, mature SLAs | 3 AZs, mature SLAs | Single/few locations; uptime depends on our ops | Local provider SLAs vary; power/backhaul risk higher |
| **Backup & DR** | Managed PITR, snapshots, cross-region replication options | Same | Self-run (wal-g + object storage); our runbook, our discipline | Local backup capability + off-site copy recommended (possibly cross-border anyway) |
| **Data residency & cross-border** | Data at rest in South Africa; processing by a US-headquartered processor → PDPA cross-border analysis required (LEGAL-VERIFY) | Data at rest in South Africa; same analysis | Data in EU/US — clearest cross-border case; PDPA analysis required (LEGAL-VERIFY) | Data in Tanzania — least cross-border exposure, but third-party sub-processors may still exist (LEGAL-VERIFY contracts) |
| **PDPA considerations** | Registration + DPA + transfer assessment; strong security tooling | Same | Same assessment with EU/US processing | Best nominal locality; verify sub-processors & breach practices |
| **Operational support** | Full managed stack; premium egress | Same | More self-ops; vendor support lighter | Local support proximity; tooling depth varies |
| **Scaling options** | Vertical/horizontal, managed everything; egress costs grow | Same | Cheap vertical scaling; bandwidth inclusive; DIY HA | Constrained by local provider catalogs |

**Latency context (cited):** Tanzania's international capacity lands at Dar
es Salaam on EASSy/SEACOM/2Africa (2Africa design capacity up to 180 Tbps
across the system); domestic last-mile quality, not the cable, is the
dominant customer-experience factor. The shopper PWA is therefore designed
low-bandwidth-first (NFR-07) regardless of host choice.

## 4. Architecture portability confirmation (NFR-13)

The request path uses only: Postgres, Redis, S3-compatible object storage,
static file serving, and the media adapter (D-2). No proprietary cloud
services (no provider-owned queues, serverless, or databases). Consequences
for each option:

- H1/H2 vs H3 vs H4 differ in **operations and cost**, not in code: the same
  Docker images, the same Alembic migrations, the same nginx topology run
  everywhere (ARCHITECTURE.md §9).
- The dominant **media egress** cost lives in the D-2 decision (SFU), not
  the app host; the app's own egress (images, API) is modest (~1–2 TB/mo at
  growth in the model).
- **Re-deployment between H options is a Phase-8-scale activity (days, not
  redesign)** — the portability requirement is met by construction; the
  only physically region-bound component is the SFU, which D-2 governs.

## 5. Preliminary reading (analysis, NOT a decision)

- **H1/H2** trade higher egress and per-resource cost for managed Postgres,
  3-AZ durability and the least ops burden — strongest default for a small
  team with production SLAs to meet.
- **H3** is dramatically cheaper and bandwidth-inclusive, attractive at
  pilot scale, but adds self-managed Postgres and single-region risk — a
  reasonable **pilot** choice if the team accepts the ops delta.
- **H4** maximizes data locality optics but introduces provider-maturity
  risk; it can also be layered later (e.g., media relay in-country while the
  primary stays regional).
- **Recommended decision process:** keep the decision open until (a) the
  PDPA legal review (PRIVACY_COMPLIANCE.md LEGAL-VERIFY items) clarifies
  cross-border posture, and (b) D-2 narrows the SFU option set, since media
  placement dominates both latency and cost. Pilot on the simulator
  (provider-independent), then decide H with measured traffic.

## 6. Sources (verified December 2026)

- AWS region list (af-south-1, 3 AZs):
  https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions.html
- AWS egress pricing model:
  https://aws.amazon.com/ec2/pricing/on-demand · https://egresscost.com/aws
- Azure South Africa North AZs (Johannesburg):
  https://news.microsoft.com/en-xm/2021/10/13/azure-availability-zones-to-enable-competitiveness-of-sa-businesses ·
  https://www.datacenterdynamics.com/en/news/microsoft-adds-availability-zones-to-south-africa-and-south-korea-azure-regions
- Azure geographies/residency:
  https://azure.microsoft.com/en-us/explore/global-infrastructure/geographies
- DigitalOcean flat pricing / included bandwidth:
  https://www.digitalocean.com/pricing
- Hetzner-style included bandwidth (~20 TB/server):
  https://gartsolutions.com/hetzner-vs-digitalocean (comparison)
- Tanzania subsea capacity (EASSy; SEACOM; 2Africa up to 180 Tbps):
  https://www.submarinenetworks.com/en/systems/asia-europe-africa/eassy ·
  https://en.wikipedia.org/wiki/2Africa · https://www.2africacable.net
- East-Africa cloud-region status (Microsoft/G42 Kenya — announced May
  2024, reported stalled May 2026):
  https://news.microsoft.com/source/2024/05/22/microsoft-and-g42-announce-1-billion-comprehensive-digital-ecosystem-initiative-for-kenya ·
  https://www.datacenterdynamics.com/en/news/microsoft-and-g42-data-center-in-kenya-stalled-due-to-lack-of-power-capacity
- PDPA cross-border transfer provisions (analysis base):
  https://www.dlapiperdataprotection.com/countries/tanzania/law.html ·
  https://legalblogs.wolterskluwer.com/arbitration-blog/the-tanzanian-personal-data-protection-act-pdpa-and-its-applicability-in-arbitration-proceedings
- **LEGAL-VERIFY**: every residency conclusion above requires Tanzanian
  legal counsel review before the D-3 decision (PRIVACY_COMPLIANCE.md §8).
