# 2026-12-29 — V2 baseline repair and economics reconciliation

- Prior head: 945175c862d399acf230a9b69d1dafdb84b8b405
- CI run 52558612811: Ruff passed, 1010 pytest passed, four failed; desktop build/tests
  and deploy verification passed. Failure cause documented in docs/issues/0003-snapshot-trend-date-fixtures.md.
- Repair: date-relative trend fixtures and cutoff regression; production behavior unchanged.
- Add six V1/V2 cent-exact contribution parity cases and documented healthy-case regression.
  Fees are deliberately supplied identically; this does not validate actual platform fees
  or equivalence of recommendations, taxes or currencies.
- Correct P&L documentation where sample output omitted software allocation.
- No network commerce calls, new credentials or deployment. No V1 removal.
- Verification: prior CI logs read; new run pending. Full audit remains open.
- Rollback: revert this commit; no schema or runtime change.
