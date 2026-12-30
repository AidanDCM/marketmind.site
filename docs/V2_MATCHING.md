# V2 product identity and match quality (offline)

Slice 3 introduces conservative matching using explicitly supplied GTIN and exact
brand, model, variant and package quantity. UPC/EAN/GTIN representations normalize
to GTIN-14 after check-digit validation. A checksum does NOT authenticate a product,
and the sample labels are not real-market accuracy evidence. Missing attributes
abstain; conflicting attributes on the same GTIN require review. Different GTINs
are not automatically merged, even if text looks similar. This sacrifices recall
to reduce false positives. No fuzzy matching or automatic source trust.

ProductIdentity.comparable constructs a canonical key for the existing EvidenceStore,
preserving condition, destination and currency. Callers must still provide truthful,
lawfully obtained attributes; the earlier raw CSV format accepts caller-supplied keys
and does not automatically resolve them. No old rows are rewritten. No external calls.

measure accepts independently labeled pairs and reports true/false positives and
negatives plus positive/negative abstentions. Precision excludes abstentions;
recall counts missed positives including abstentions; coverage reports the fraction
decided. Undefined denominators return None, not a perfect score. Tests include
deliberately contradictory labels to demonstrate that valid identifiers can still
be incorrectly supplied. A real holdout dataset, sampling method, confidence intervals
and per-category measurements remain necessary before asserting match accuracy.

Limitations: strict string equality, no barcode catalog, no automatic discovery,
no as-of identity catalog or source authenticity. Existing evidence history supports
as-of offer retrieval; identity labels themselves are not time-versioned yet.

Focused tests: python -m pytest -q tests/test_v2_matching.py tests/test_v2_evidence.py
Full CI required before merge. No commercial actions or credentials.
