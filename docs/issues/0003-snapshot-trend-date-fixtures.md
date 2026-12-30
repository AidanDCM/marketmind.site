# 0003 — Rolling snapshot trend fixtures expired

- Observed 2026-12-29 on PR #134, CI run 52558612811, backend job 162619598750.
- Symptom: four trend tests returned zero rows or indexed an empty list. Backend
  1010 passed, 4 failed; Ruff, desktop and deploy smoke succeeded.
- Root cause: fixed June 2026 fixture dates were outside the real 90-day window in
  December. Production cutoff logic behaved as written; no V2 source was involved.
- Fix: use dates relative to today, assert fixture POST success, and add an exact
  cutoff/one-day-before regression. No change to production endpoint behavior.
- Failed attempts: none; inspected actual CI logs and endpoint before editing.
- Verification: new CI result pending at commit creation.
- Reusable lesson: rolling-window tests need relative or explicitly frozen clocks.
