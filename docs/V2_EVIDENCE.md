# V2 evidence store (offline only)

Slice 2 introduces a dedicated SQLite evidence file, separate from V1 migrations.
Use synthetic fixtures or datasets you have permission to use. Never store credentials,
personal customer data, or restricted sources here. The store does not independently
authenticate submitted data. It cannot fetch, publish, place orders or spend.

Canonical CSV columns in exact order:

```csv
source,listing_id,observed_at,product_id,variant,condition,destination,currency,item_price,buyer_shipping,delivery_days
fixture-source,listing-1,2026-01-01T00:00:00+00:00,fixture-1,blue,new,US,USD,3000,500,5
```

Prices are integer minor units in the specified currency. Empty delivery means unknown.
Timestamps must be timezone aware, normalized to UTC. Listing IDs are source-specific;
within source/destination/currency a listing identifies one variant at a time.
Identity is supplied, not inferred. CSV format is intentionally strict. 10,000 records
per batch, 10 million characters per CSV. No external dependencies.

Python API: parse_csv(text, dataset="synthetic-fixture") produces validated Evidence.
EvidenceStore(path).import_batch(records) writes an atomic transaction. Repeated
identical observations are duplicates (first dataset provenance retained), conflicts
abort the complete batch, and the original stays intact. current(identity, as_of=clock,
max_age=window) ranks the latest observation per listing within the specified destination
and currency, then filters exact identity. Future and expired observations are excluded.
No missing-delivery value is interpreted as free or instant shipping.

Limitations: caller-provided evidence, identity and source labels are not authentication;
no cost or demand storage yet; no source availability status or supplier verification.
Current view is a bounded research snapshot, not guaranteed current market availability.
Backup the separate database while no writer is active; no production deployment yet.
For rollback, revert the slice; never delete user evidence silently.

Focused tests: python -m pytest -q tests/test_v2_evidence.py tests/test_v2_research.py
Full CI required before merge. No claims of commercial profitability.
