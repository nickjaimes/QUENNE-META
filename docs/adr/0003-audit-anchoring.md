# ADR-0003 — Audit Anchoring: WORM vs On-Chain

**Status:** ✅ Accepted
**Date:** 2026-12-06
**Deciders:** N. Santiago
**Related:** QM-TS-001 §6.8.4, §16.3

## Context

The Audit Ledger (§6.8) is a Merkle-chained, append-only record. To detect tampering — including tampering by a compromised META component — periodic anchors must be written to an external store the platform itself cannot modify. Two candidate backends were evaluated:

1. WORM storage (S3 Object Lock in compliance mode, GCS Bucket Lock, Azure Immutable Blob)
2. On-chain anchoring (Ethereum L2, Bitcoin via OpenTimestamps)

Each anchor is {seq, hash, ts, previous_anchor_hash}. Anchors are immutable for the configured retention period.

## Decision

WORM storage is the default. On-chain anchoring is optional and MAY be enabled per deployment for additional third-party verifiability.

| Dimension | WORM (default) | On-chain (optional) |
|---|---|---|
| Latency per anchor | ≤100 ms | 12 s (L2) to 60 min (Bitcoin) |
| Cost per anchor | negligible | per-tx gas or timestamp fee |
| Verifier independence | provider trust | public chain |
| Retention guarantee | contractual + technical | permanent |
| Regulatory acceptance | widely accepted (SOC 2, HIPAA) | evolving |

Anchors are written every 10,000 entries by default (audit.anchor_interval), or every 60 minutes, whichever comes first. Anchor verification MUST be performed on restore and on every GET /v1/audit/verify request.

## Consequences

**Positive**

· Sub-second anchor latency; compatible with high-throughput operation.
· No new infrastructure dependency; S3/GCS already in the standard deployment.
· Broad regulatory acceptance.

**Negative**

· Trust in the WORM provider is required. Provider compromise or legal compulsion can theoretically violate immutability (mitigated by dual-provider anchoring for restricted retention).
· No public verifiability by third parties out of the box.

**Neutral**

· On-chain anchoring remains available for deployments that require public attestation (e.g., Project Sentinel, planetary defense disclosure).

## Alternatives Considered

| Alternative | Why rejected as default |
|---|---|
| On-chain only | Latency and cost incompatible with default throughput; not needed by most deployments |
| No external anchoring | Insufficient — a compromised META could rewrite the whole chain |
| Email/notarization | Not machine-verifiable |
| Dual WORM providers (both required) | Recommended for restricted classification — kept as a per-classification policy, not a default |

## References

· QM-TS-001 §6.8.4 (Anchoring), §16.3 (Chaos scenarios)
· SOC 2 CC7.2 (Monitoring), HIPAA §164.312(b) (Audit controls)
