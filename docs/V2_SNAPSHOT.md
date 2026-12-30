# V2 frozen research snapshots and integrated reports

EvidenceSnapshot captures a bounded tuple from the SQLite store using one ordered
SELECT. The content digest covers all canonical record values, including source
and first-import dataset provenance. It is independent of input order. Duplicate
keys and oversized snapshots are rejected, not silently truncated. The object
contains immutable records and is not affected by subsequent database imports.
It supports the same as-of exact-identity lookup semantics as the live local store.

The integrated offline research_report combines a snapshot replay with source-scoped
descriptive demand summaries. Both evidence and demand inputs have content hashes.
Demand coverage does not authorize anything or replace scenario order assumptions.
Missing demand is explicitly visible even if hypothetical unit economics are positive.

Limitations: this is an in-memory snapshot, not a durable archive, signed manifest,
or bitemporal history. Retain original authorized data to reproduce it later.
Hashes do not authenticate data or prove when the source first knew an observation.
Backfilled data already present before capture can still bias a historical analysis.
The report does not hash every policy or scenario input; retain those separately.
No real-market forecasting, network access, credentials or commercial execution.
Focused tests: python -m pytest -q tests/test_v2_snapshot.py
