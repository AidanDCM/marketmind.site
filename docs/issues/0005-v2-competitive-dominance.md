# V2 competitive dominance defect

Reported 2026-12-30 by independent reviewer: a $300 offer with 20-day delivery
could qualify against a $30 offer with 2-day delivery. Source inspection at
893e688 confirms evaluate computed savings and speed but did not use them as gates.
No runtime reproduction was executed before this patch.

Correction: exact current rival with no worse delivered price or delivery and
strict improvement on either blocks eligibility. Missing delivery triggers review.
No exception for speculative differentiation. Non-dominance is not proof of demand,
quality, legality or sales. Tax/duty and delivery reliability are not modeled here.
Tests cover extreme dominance, ties, tradeoffs, unknowns and replay integration.
CI pending. No live actions or V1 changes.
