# 2026-12-29 — V2 slice 3: conservative identity resolution

- Prior head: 36bc114760f07a6bf3b711ceedc70b16801e2c71.
- Verified prior CI: run 52560189643, Ruff passed, 1038 pytest passed (one warning),
  frontend and API smoke passed. Evidence store implementation verified on fixtures.
- Why: exact supplied identity keys do not by themselves resolve product identifiers.
- Where: marketmind/v2_matching.py, tests/test_v2_matching.py, docs/V2_MATCHING.md,
  V2 North Star, operating index, owner manual and changelog.
- What: GTIN normalization/checksum, required exact attributes, abstain on missing or
  conflicting evidence, canonical comparable key, labeled precision/recall/coverage.
- Risks: identifiers can be incorrectly supplied; conservative matching misses some
  equivalences; source verification and historical label versioning remain open.
- Verification: new regression tests authored, CI pending at commit creation.
  No real-world match-accuracy claims, network access, transactions or new credentials.
- Rollback: revert slice; no existing data migration or deletion.
- Next: broader cost scenarios, historical replay with independently labeled data.
