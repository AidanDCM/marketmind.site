# 2026-12-29 — V2 slice 6: descriptive demand evidence and replay repair

- Prior head: 9c2addeec808788b24690e1a97af34df202e106a. CI 52561958034 failed Ruff B905; pytest did not run.
  Frontend and API smoke passed. See issue 0004. Last green run 52561312739: 1076 pytest.
- Replace shifted zip with itertools.pairwise; preserve chronological guard.
- Add source-scoped historical daily aggregate summaries with as-of availability,
  explicit coverage, duplicate/conflict handling and stockout/incomplete exclusions.
- Tests: synthetic negative controls for missing vs zero, future knowledge, conflicts,
  different sources/identities, invalid counts and category reconciliation.
- No source authentication, market demand forecast, live connector, personal customer
  data or financial authorization. Standalone descriptive component, not yet replay-integrated.
- New CI pending. No schema migration or deletion; revert commit for rollback.
