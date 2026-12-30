# 2026-12-29 — V2 slice 2: offline evidence store

- Prior head: a4609999a845146b29a22cb7ad04bb1769e766dc.
- Prior verified CI: run 52559423905; Ruff passed, 1022 pytest passed with one warning,
  desktop build/tests and API smoke passed. Baseline repair and reconciliation verified.
- Why: single-offer fixture calculations cannot support repeatable dataset research.
- Where: marketmind/v2_evidence.py, tests/test_v2_evidence.py, docs/V2_EVIDENCE.md,
  V2 North Star and owner/index/changelog documentation.
- What: strict CSV schema, immutable observation key scoped to source/listing/market,
  transactional duplicate/conflict handling, first-import provenance, UTC timestamps,
  deterministic as-of exact-identity selection; integration with offline comparator.
- Risks: source/identity supplied not verified; first provenance only; separate schema
  and no live data connector. 10k-row batch bound; scale/performance not benchmarked.
- Verification: new regression tests authored; new CI pending at commit creation.
  No live transactions or external calls. Full Atomic Audit remains open.
- Rollback: revert slice, retain dedicated research database as owner data.
- Next: dataset quality/matching metrics, historical replay and cost evidence.
