# V2 historical research replay (offline only)

Slice 5 connects the evidence store, conservative product identity, offer comparison
and financial scenarios using explicit historical clocks. Inputs are synthetic or
authorized data. Nothing executes externally; no market forecasting is implemented.

ReplayPoint contains the research clock, complete identity, hypothetical offer,
assumptions-known-at timestamp and scenario. Supply strictly increasing points and
a holdout-start timestamp. Future candidate observations and future assumptions
block the case without calculations; incomplete or conflicting identities abstain.
EvidenceStore selects exact matching observations at or before the clock and within
the configured freshness window. The candidate's own source is excluded.
The comparator uses the same return reserve as the scenario engine. Only qualified
research cases get a scenario result; no real-world execution is authorized.
Each entry retains its evidence source/listing/timestamp/dataset references and reasons.

The chronological partition is a label only; this is not a trained model or a
validated holdout performance estimate. Monthly scenarios overlap and must not be
summed as realized profit. No demand estimates, transactions or return forecasts.
Supply a frozen evidence database for reproducible runs; concurrent imports may
alter the results. Observation time and caller-supplied assumptions-known-at are
not independently verified first-availability timestamps. Backfilled evidence and
historical identity changes may still introduce bias; bitemporal storage, immutable
dataset manifests and independently sourced labels remain future requirements.
No source authenticity or supplier verification is inferred.

Focused tests: python -m pytest -q tests/test_v2_replay.py
Full CI required before merge. No changes to V1 or production deployment.
