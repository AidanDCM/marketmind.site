# 2026-12-29 — V2 research foundation

- Author: ChatGPT, on owner request.
- Baseline: a3dd89454220d8947df59f96a168ac8c59872b87
- Where: marketmind/v2_research.py, tests/test_v2_research.py, docs/V2_NORTH_STAR.md,
  README.md, OPERATING_INDEX.md, OWNER_MANUAL.md and CHANGELOG.md.
- Why: move from store-centric planning to comparable-offer research and simulation.
  Previous docs described only a static page despite existing backend and desktop.
- What: integer minor-unit math, conservative fee rounding, explicit exact-match identity,
  timestamp freshness including future rejection, supplier review signal and synthetic
  demo. No network or execution capabilities. V1 unchanged.
- Risks: caller-supplied identities, evidence and costs may be incorrect; source IDs
  are not authentication, fee model simplified, delivery estimates not guaranteed.
  No demand forecasting, persistence or integration yet.
- Verification: GitHub source inspected; regression tests authored. Local pytest/ruff
  and full CI have not been executed in this connector session at commit creation.
  Draft PR is the review boundary; record actual CI output before merge.
- Rollback: revert this slice or leave the feature branch unmerged; no DB migration.
- Follow-up: reconcile V1 math, add evidence storage and run full suite. Full atomic
  audit and verified donor-component integration remain open.
- Reuse: evaluate freshness/offer comparator as future Parts & Pieces contributions
  after independent validation. No donor repository edits.
