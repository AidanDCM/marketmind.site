# MarketMind V2 / Universal Commerce Engine

Status: eighth migration slice, 2026-12-30. V1 baseline: a3dd89454220d8947df59f96a168ac8c59872b87.
The $2,000/month operating-profit objective is aspirational, not a forecast.

## Scope and boundaries

A standalone, low-cost, cloud-capable research and simulation platform, with an optional
read-only UDB diagnostics integration. Compare legitimate products and business models
using authorized observations, exact product identity, delivered prices, verified delivery
evidence and conservative economics. Prefer real customer value over deceptive urgency,
spam, fake discounts, or automatic undercutting. No live execution, account creation,
customer contact, payment, ordering, credentials or purchases in V2 research mode.
Any later live workflow needs separate eligibility, adult oversight where applicable,
platform compliance and explicit review. Existing V1 approval invariants remain unchanged.

## Migration decisions

- Preserve V1 FastAPI, React, data migrations, approval gate, experiment rules, CI and
  regression history. Do not rename or remove routes until dependency and compatibility
  tests establish a replacement.
- Replace the stale static-only description with the actual architecture/status.
- Adapt MarketMind scoring and financial patterns, not duplicate an entire operator.
  Research V2 integer-minor-unit economics is isolated until a reconciliation test
  proves parity with V1 where the input definitions agree.
- Parts & Pieces evidence source guard inspires freshness checks. Use explicit policy
  validation rather than an empty gate approving by default. Ledger corruption needs
  separate remediation; don't silently discard records. No new cross-repo dependency.
- Revenue-Watch monitoring/incident records are candidates for a later independently
  tested integration. Collectors adapter stubs are not functioning data integrations.
- UDB is not the commerce runtime. No credentials or customer records exposed to it.

## Slice 1: offline research core

Implemented: identity contract, observation provenance and timestamps, delivered-price
comparison, conservative integer money math, per-offer contribution and configurable
margin floors, supplier review signal, hypothetical monthly result, synthetic demo.
Not implemented: verified data acquisition, independently authenticated source evidence,
tax/duty and multi-currency rules, actual product identity resolution, demand models,
database, scheduling, UI, support or marketplace adapters. A source string and review
flag are fixture inputs, not proof of verification. Fees are a simplified percentage
of delivered price plus a fixed fee; callers must not infer actual marketplace rules.

## Slice 2: offline evidence store

See [V2 evidence store](V2_EVIDENCE.md). Dedicated SQLite observation persistence,
strict CSV ingestion, atomic conflict handling and time-bounded exact matching are
implemented. Slice 2 CI passed 1038 pytest tests, lint, frontend and API smoke checks.

## Slice 3: conservative product matching

See [V2 matching](V2_MATCHING.md). GTIN checksums, exact attributes, abstention and
labeled match-quality metrics are implemented for supplied offline identities. Real-market
accuracy and identity time-versioning are unverified. Slice 3 CI passed 1059 pytest,
lint, frontend and API smoke checks.

## Slice 4: offline financial stress scenarios

See [V2 scenarios](V2_SCENARIOS.md). Deterministic return-loss, cost, volume and
cash timing scenarios are implemented. Inputs are assumptions, not forecasts;
actual fee schedules, shipping data and demand validation remain outstanding.
Slice 4 CI passed 1076 pytest, lint, frontend and API smoke checks.

## Slice 5: historical research replay

See [V2 replay](V2_REPLAY.md). As-of evidence, exact identity, scenario reconciliation
and chronological holdout labels are connected; first CI failed lint B905, repaired using
pairwise; repair verified in CI 52565834512. No demand forecast,
immutable dataset versioning or independently verified availability timestamps yet.

## Slice 6: descriptive demand evidence

See [V2 demand evidence](V2_DEMAND.md). Source-scoped observed order summaries,
coverage, missingness, conflict and availability checks. No demand forecast or real
market accuracy claims. Slice 6 CI passed 1100 pytest.

## Slice 7: frozen research reports

See [V2 snapshots](V2_SNAPSHOT.md). In-memory content-hashed evidence and descriptive
demand integrated with replay. Persistent archives and complete run manifests remain
outstanding. Slice 7 CI passed 1108 pytest (run 52566583636).

## Slice 8: competitive evaluation gate

Offline review now blocks price/delivery dominance by an exact, current rival and
abstains when delivery evidence is incomplete. Ties and tradeoffs are not proof of
commercial viability. See [independent review register](V2_REVIEW.md). CI pending.

## Next independently testable slices

1. Verify the baseline and reconcile V1/V2 calculations, repair discrepancies.
2. Normalize authorized historical datasets and persist evidence with conflict handling.
3. Add exact product matching and measured match-quality metrics, reject uncertain joins.
4. Extend model to shipping uncertainty, fee schedules, returns and cash-flow scenarios.
5. Add historical replay and holdout tests; quantify error and report unknowns.
6. Add read-only dashboard and monitoring with fixture data; test backup/recovery.
7. Add sandbox-only lifecycle and support simulations with idempotency and escalation.
8. Complete operational audit before considering any real commercial pilot.

## Acceptance

Slice 1: no network or credentials, synthetic fixtures reproducible, loss/stale data/
wrong identity/supplier review tests, no actions emitted beyond review/simulation.
Full lint, pytest, and CI must pass before merge. Preserve V1 and test count guards.
Later: reproducible integrated replay, measured data quality and risk/error handling;
profit claims require actual authorized commercial records, never simulation alone.

## Removal policy

Remove outdated claims now; archive redundant code only after an inventory of imports,
routes, migrations, UI references and tests, with rollback and regression proof.
No files deleted in slice 1. Full atomic audit remains pending before release.
