# MEDIA_PROVIDER_COMPARISON.md — D-2 Decision Input

Version 0.2.0 · 2026-12-17 · Status: **OPEN DECISION — no provider selected** (review §3 D-2)

Purpose: give the Project Owner everything needed to choose the live-video
media provider, per the nine comparison axes the review required. The
architecture already guarantees provider independence
(`MediaProvider` interface — ARCHITECTURE.md §7.6, FR-MED-09), so this
decision changes configuration and one adapter, never the data model or the
client protocol. All prices are public list prices verified December 2026;
they change frequently — re-verify at decision time. All cost arithmetic is
reproducible: `scripts/angaza_cost_models.py` (output embedded below).

## 1. Requirements the provider must satisfy (from REQUIREMENTS)

Low-latency interactive shelf video (< 1.5 s glass-to-glass NFR-01);
adaptive bitrate/simulcast + audio-only fallback (FR-MED-04/05); token-based
per-session authorization + force-termination (FR-MED-08); per-store usage
metering (FR-MED-06); RTSP/WebRTC camera ingestion (future hardware phase);
recording is **not** required for MVP (optional axis); Tanzania/East-Africa
viewer latency as good as achievable; predictable cost at pilot (5 stores)
and growth (50 stores).

## 2. Candidates

| # | Candidate | Class | Summary |
| --- | --- | --- | --- |
| M1 | **LiveKit Cloud** (managed) | Managed WebRTC SFU | Open-source core, managed global SFU; project pinned to a data region; per-participant-minute connection fee pricing |
| M2 | **LiveKit self-hosted** (open-source server) | Self-hosted SFU | Same protocol/SDKs, our own media servers (e.g., on the app host or a nearby VPS); egress bandwidth is our cost |
| M3 | **Agora (RTC Video)** | Managed global RTN | Proprietary SD-RTN™ global network with strong emerging-market presence; published $0.59/1k video-min pricing (10k free min/mo) |
| M4 | **Daily.co** (Video SDK) | Managed WebRTC | Established WebRTC API; published per-participant-minute pricing ($0.004/part-min, 10k free min/mo); recording available per-minute |
| M5 | **Twilio Programmable Video** | Managed WebRTC | Announced EOL Dec 2026, then reversed (remains standalone for now) — the EOL scare itself is a lock-in/vendor-risk data point |

(Self-hosting generic OSS SFUs — mediasoup/janus — is covered under M2's
analysis; LiveKit is the representative because the SDK/protocol stays
identical between M1 and M2, making a hybrid path possible.)

## 3. Comparison across the review's nine axes

| Axis | M1 LiveKit Cloud | M2 LiveKit self-hosted | M3 Agora | M4 Daily.co | M5 Twilio Video |
| --- | --- | --- | --- | --- | --- |
| **Cost at pilot scale** (5 stores, ~29.9k part-min/mo — §5 model) | ~$15/mo at published $0.0005/part-min connection fee | ~$20–60/mo (VPS(s) sized for ~250 GB egress + CPU) | ~$12/mo (first 10k min free, then $0.59/1k) | ~$80/mo ($0.004/part-min, 10k free) | Not re-quoted (see risk) |
| **Cost at growth** (50 stores, ~1.31M part-min/mo) | ~$650/mo | ~$900/mo+ (≈9.8 TB egress; rises with viewers) | ~$764/mo | ~$5,180/mo | — |
| **TZ latency & connectivity** | No African region (EU/US project regions today); RTT ≈ 250–350 ms from TZ over subsea cables | Wherever we host it — could sit in the same region as the app (best possible control) | Strongest story: SD-RTN edge routing targets <70 ms routing and has historical presence in emerging markets | Global WebRTC mesh, no published Africa edge detail | Global, no published Africa edge detail |
| **Bandwidth / media egress cost** | Included in usage price | **Our egress**: at AWS-style $0.09/GB ≈ $881/mo at growth; ~$0 on hosts with included bandwidth (e.g., Hetzner-style 20 TB plans) — depends on D-3 | Included | Included | Included |
| **Reliability & uptime** | Managed SLA; region pinning limits blast radius | **Our ops burden**: TURN/SFU scaling, restarts, monitoring (single-region risk on MVP budget) | Carrier-grade marketing; real-time path redundancy | Managed SLA | Managed SLA |
| **Security & access control** | Server-issued join tokens (fits our token model) | Same (we run token service) | App tokens/roles | App tokens | App tokens |
| **Recording** (optional) | Available (Egress service) | Available (self-run) | Available | Per-minute recording pricing | Available |
| **Regional availability & data processing** | Project region pinning (US/EU today) — PDPA cross-border analysis required (§5 LEGAL-VERIFY) | Data stays with our hosting choice (couples to D-3) | Processes via global network; DPA + cross-border review required | US/EU processing; DPA review | US/EU processing |
| **Operational complexity** | Lowest (adapter + config) | Highest (media-server ops on top of app ops) | Low | Low | Low |
| **Migration / lock-in** | Same protocol as M2 → **exit path exists** (cloud→self-host migration is a documented LiveKit pattern) | Open source = no vendor lock-in | Proprietary SDK/protocol — highest switching cost | Proprietary-ish API | Demonstrated lock-in risk (EOL announcement) |

## 4. Cost model (from `scripts/angaza_cost_models.py`, printed output)

```
Pilot participant-minutes/store/mo : 5,975   (3 public × 45 min × 8 + 10 1:1 × 15 min × 2, ×4.33 wk)
Pilot total (5 stores)             : 29,877
Growth participant-min/store/mo    : 26,100  (1 public × 60 × 12 + 5 1:1 × 15 × 2, ×30 d)
Growth total (50 stores)           : 1,305,000

Provider                                      Pilot $/mo   Growth $/mo
Agora (video, $0.59/1k min)                       11.73        764.05
Daily.co ($0.004/part-min)                       79.51      5,180.00
LiveKit Cloud ($0.0005/part-min conn.)            14.94        652.50

Self-hosted egress @1 Mbps avg viewer: pilot ≈ 224 GB, growth ≈ 9,788 GB/mo
AWS-style egress ($0.09/GB): pilot ≈ $11/mo, growth ≈ $881/mo
Included-bandwidth VPS: ~$0 incremental egress (couples to D-3)
```

Caveats (all cited in §6): LiveKit Cloud's participant-minute connection fee
is their published starting rate and drops with volume; their billing also
has a 10-second minimum per session (negligible at 15+ min sessions,
material for short 1:1 slots); Agora's free tier (10k min/mo) covers the
whole pilot for free; provider list prices change — re-quote before
deciding. Simulcast changes per-viewer bitrate (assumed 1 Mbps average
already reflects layer adaptation).

## 5. Preliminary reading (analysis, NOT a decision)

- **If managed simplicity wins:** Agora has the strongest latency story for
  East Africa and near-zero pilot cost, but the highest lock-in
  (proprietary SDK). LiveKit Cloud has a clean exit path to self-hosting
  (same protocol) but no African edge today.
- **If cost control + data locality win:** self-hosted LiveKit on a
  bandwidth-inclusive host keeps media processing in our chosen region (D-3)
  and avoids per-minute vendor fees, at the price of media-server
  operations — a real cost for a small team.
- **The architecture does not preclude any option** (that was the review's
  requirement): D-2 can be revisited after the pilot measures actual usage
  (`media_sessions` metering, FR-MED-06).
- **Recommended decision process:** run the Phase 3–4 pilot on the
  **simulator**, then a 2-store live trial with 1–2 of M1/M2/M3 in parallel
  (the adapter makes A/B feasible), decide on measured TZ latency + real
  cost data. The decision trigger is documented in DECISIONS.md §Open.

## 6. Sources (verified December 2026)

- LiveKit Cloud pricing/billing/regions:
  https://livekit.com/pricing · https://docs.livekit.io/deploy/admin/billing ·
  https://docs.livekit.io/deploy/admin/regions ·
  region checklist https://livekit.com/blog/checklist-for-regional-deployments ·
  pricing-model change https://livekit.com/blog/towards-a-future-aligned-pricing-model
- LiveKit self-hosting: https://docs.livekit.io/transport/self-hosting ·
  https://github.com/livekit/livekit
- Agora pricing & network: https://www.agora.io/en/pricing ·
  https://www.agora.io/en/software-defined-real-time-network ·
  third-party comparison https://meetrix.io/blogs/video-api-pricing-agora-daily-livekit-twilio
- Daily.co pricing: https://www.daily.co/pricing/video-sdk ·
  https://www.daily.co/pricing
- Twilio Video EOL reversal: https://www.twilio.com/en-us/changelog/-twilio-video-will-remain-a-standalone-product ·
  https://bloggeek.me/twilio-programmable-video-back
- AWS egress pricing reference for the self-hosted model:
  https://aws.amazon.com/ec2/pricing/on-demand ·
  https://egresscost.com/aws
- **LEGAL-VERIFY**: any provider processing personal data (faces/voices on
  streams) requires a DPA and a PDPA cross-border assessment — see
  PRIVACY_COMPLIANCE.md §7 (pending Tanzanian legal counsel review).
