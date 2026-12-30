# Ecosystem Fact Freshness and Source Review

## Purpose

Prevent stale, unsourced, or environment-specific ecosystem claims from being presented as current facts.

## Source files and tests to inspect

- `ecosystem.py`
- `direct_facts.py`
- `fact_freshness.py`
- `test_ecosystem.py`
- `test_part33_freshness.py`
- `test_part66_fact_age.py`

## Operating guidance

Every material ecosystem claim should retain its source and the context in which it applies. Network-specific facts must identify the network; time-sensitive facts need a review or expiry policy. Distinguish confirmed official behavior from estimates, proposals, and unfinished work. This checklist does not claim that any data source is current.

## Review sequence

1. Trace how facts are imported, normalized, stored, and retrieved.
2. Verify that each fact has a usable source and a clear subject.
3. Check timestamps, freshness thresholds, and stale-fact behavior.
4. Check conflicting sources and preserve disagreement rather than silently selecting a convenient value.
5. Verify network and environment qualifiers survive retrieval.
6. Confirm missing sources are surfaced as uncertainty.
7. Add tests for stale, contradictory, incomplete, and unsupported facts.

## Regression checklist

- [ ] Imported facts retain source attribution.
- [ ] Time-sensitive facts have a freshness policy.
- [ ] Stale facts are not presented as current without qualification.
- [ ] Conflicting sources remain visible for review.
- [ ] Network-specific claims retain their network context.
- [ ] Unsupported questions do not trigger invented values.
- [ ] Tests cover freshness and provenance boundaries.

## Change record

Record source URL, observation date, network/environment, fact identifier, review date, and the actual test result. Do not treat a model-generated citation as proof that a source supports a claim.

## Related references

- `ecosystem.py`
- `fact_freshness.py`
- `docs/ECOSYSTEM.md`
- `docs/CHAIN-PAGE-CLAIMS.md`
