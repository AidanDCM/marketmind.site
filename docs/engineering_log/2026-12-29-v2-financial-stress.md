# 2026-12-29 — V2 slice 4: offline financial stress scenarios

- Prior head: 27cefaeeba770c7ba9116c5f3ea9e7d0cad87d1b.
- Verified prior CI: run 52560764393, Ruff passed, 1059 pytest passed (one warning),
  frontend and API smoke passed. Product matching tests verified on fixtures.
- Why: isolated point estimates conceal cost, return, volume and cash timing downside.
- Where: marketmind/v2_scenarios.py, tests/test_v2_scenarios.py, docs/V2_SCENARIOS.md,
  V2 North Star, owner/index/changelog.
- What: bounded deterministic scenarios, incremental return reserve with double-count
  guard, fixed overhead, break-even/target math, downside report, separate cash timing.
- Risks: costs and order assumptions unverified; simplified fee and settlement model;
  no probabilities, real-world forecasts or live transaction capabilities.
- Verification: regression tests authored; replacement CI pending at commit creation.
- Rollback: revert slice, no migrations or data deletion.
- Next: deterministic historical research replay; no commercial execution enabled.
