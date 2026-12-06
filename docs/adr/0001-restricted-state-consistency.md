# ADR-0001 — Cross-Region Consistency for restricted State

**Status:** ✅ Accepted
**Date:** 2026-12-06
**Deciders:** N. Santiago
**Related:** QM-TS-001 §6.4.4, §11.4, §13.1.2

## Context

The State & Memory Bus (§6.4) supports four data classifications: public, internal, confidential, restricted. In a multi-region deployment, confidential and lower classifications may be replicated across regions with eventual consistency. For restricted data — which includes medical PHI, orbital control parameters, and physical-actuation intents — the question arises whether cross-region replication should offer strong consistency, or whether regional isolation is mandatory.

Strong consistency for restricted would require synchronous cross-region writes, adding 100–300 ms latency per write, imposing a hard availability dependency on the inter-region link, and creating a single logical shard whose failure stops the whole platform.

## Decision

restricted data MUST NOT cross region boundaries by default. Regional isolation is mandatory.

· Cross-region replication of restricted namespaces is disabled in v1.0. Operators MAY enable it per-namespace via an explicit, signed policy that names the classification, the regions, and the transport.
· When enabled, replication MUST use payload encryption with keys held in the destination region's HSM — the source region never possesses plaintext outside its boundary.
· The State Bus MUST expose state.read_sensitive audit entries for every cross-region read of confidential+ data.

## Consequences

**Positive**

· Eliminates the latency and availability coupling of strong cross-region consistency.
· Preserves the blast-radius property that a regional failure cannot compromise restricted data elsewhere.
· Aligns with GDPR Art. 44+ (data transfers) and HIPAA §164.312(e) (transmission security) by default.

**Negative**

· Applications requiring cross-region coordination on restricted data must do so through explicit, audited workflows, not transparent replication.
· Operators who legitimately need cross-region access face additional configuration and audit burden.

**Neutral**

· confidential and below are unaffected; they continue to replicate with eventual consistency (≤2 s).

## Alternatives Considered

| Alternative | Why rejected |
|---|---|
| Strong consistency via synchronous replication for restricted | Couples availability to the inter-region link; fails regional-failure tests; violates GDPR data-minimization spirit |
| Global single-writer authority for restricted | Becomes a hot path and a single point of trust; conflicts with SPIFFE's per-region identity model |
| Opt-in per-tenant replication without policy gating | Insufficient governance; no audit trail of who authorized cross-region flow |

## References

· QM-TS-001 §6.4.4 (Consistency model), §11.4 (Data classification), §13.1.2 (Multi-region topology)
· GDPR Art. 44–49 (Transfers)
· HIPAA §164.312(e) (Transmission security)
