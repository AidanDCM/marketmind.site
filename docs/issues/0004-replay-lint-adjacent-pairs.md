# 0004 — Replay lint gate failure

CI 52561958034 backend failed Ruff B905 on adjacent-point zip without explicit strict.
Backend pytest was skipped; frontend and API smoke passed. Replace shifted zip with
itertools.pairwise, which expresses adjacent comparisons directly in Python 3.10+.
Existing duplicate/reversed timestamp regressions remain intact. New CI pending.
No lint configuration or test weakening. No failed repair attempts.
