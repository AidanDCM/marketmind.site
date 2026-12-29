# 2026-12-29 — V2 slice 5: historical research replay

- Prior head: ee3af326cf8b94987503534596a4dde757d71b3b.
- Verified CI: run 52561312739, Ruff passed, 1076 pytest passed (one warning),
  frontend build/tests and API deployment smoke passed.
- Why: connect independent research components and detect timestamp leakage.
- Where: marketmind/v2_replay.py, tests/test_v2_replay.py, docs/V2_REPLAY.md,
  V2 North Star, owner/index/changelog.
- What: strictly increasing research clocks, explicit holdout boundary, complete
  canonical identity, as-of evidence references, rejection of future assumptions,
  financial reconciliation, review-only blockers and reproducibility tests.
- Risks: source timestamps and assumptions are caller-supplied; no bitemporal
  store, immutable manifest, actual demand or validated holdout performance yet.
  Freeze data for repeatable runs. No external transactions or credentials.
- Verification: regression cases authored; new CI pending.
- Rollback: revert slice, no migration or deletion.
- Next: dataset availability and demand measurement quality, read-only research UI.
