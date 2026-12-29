# V2 descriptive demand evidence

This offline module summarizes aggregate, caller-supplied daily order observations for
one exact identity and one source. No personal customer data, external APIs or live
execution. It measures historical observed orders, not future sales or total market
demand. A source label does not authenticate evidence.

The UTC daily window ends before the as-of clock. Data must be known after the day
ends and no later than as-of. Zero orders on a complete, fully available day are a
valid observation. Missing, incomplete, availability-limited and contradictory days
are excluded and reported separately. Identical duplicate observations are deduplicated.
Do not combine overlapping source populations or treat stockouts as positive demand.
The coverage rule is caller-specified, not a statistically calibrated confidence level.
The mean describes usable days only and may be biased by missingness, selection,
availability and historical conditions. No forecast or commercial qualification follows.

Focused tests: python -m pytest -q tests/test_v2_demand.py tests/test_v2_replay.py
Next: frozen input manifests, historical availability evidence, and independent datasets.
