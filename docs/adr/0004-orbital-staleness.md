# ADR-0004 — Orbital Manifest Staleness Limit

**Status:** ✅ Accepted
**Date:** 2026-12-06
**Deciders:** N. Santiago
**Related:** QM-TS-001 §6.1.3, §13.1.3, §14.1.3

## Context

META proxies deployed to orbital and deep-edge nodes (§14.1.3) cannot maintain continuous connectivity to the core. During link loss, they serve a cached registry snapshot and a cached policy bundle. If these caches are too stale, the proxy may route a task to a subsystem that has since been deregistered, or enforce policy that has since been revoked.

The question: after how long does a cached snapshot become unsafe to serve?

Relevant factors:

· Orbital round-trip latency: 5–50 ms (LEO) to 600–1200 ms (GEO).
· Typical link outage cadence: minutes (cloud cover, handover, anomaly).
· Policy revocation cadence: ad-hoc (kill-switch), scheduled (bundle rollout), rare (break-glass bypass).

## Decision

Default maximum staleness: 5 minutes (300 s). Beyond this, the proxy MUST fail closed for all non-public classifications.

Specifically:

· **public** tasks: MAY continue to serve from cache indefinitely, with a registry.stale metric incremented.
· **internal** and **confidential**: MUST deny with 503 REGISTRY_STALE after 5 minutes.
· **restricted**: MUST deny after 60 seconds of staleness (five times stricter).
· Kill-switch state MUST be treated as engaged (fail-safe on kill-switch, though ADR-0005 notes the nuance) after 10 minutes of staleness, until a heartbeat confirms otherwise.

Operators MAY tune max_staleness_s per node, but MUST NOT exceed 15 minutes for any classification above public.

## Consequences

**Positive**

· Bounds the worst-case behavior of a disconnected node to a well-defined, classification-aware window.
· Restricted workloads (actuation, orbital maneuvers, medical) fail closed much sooner than lower-risk workloads.
· The 5-minute default matches typical GEO handover windows and LEO outage cadences.

**Negative**

· Some legitimate tasks are denied during extended link loss, requiring operator intervention (manual cache refresh, or an explicit stale_ok=true flag with elevated audit).
· Deep-space nodes (lunar, Mars) require a per-deployment override; this ADR does not cover them.

**Neutral**

· registry.stale becomes a first-class metric; runbook docs/runbooks/registry-stale.md documents the response.

## Alternatives Considered

| Alternative | Why rejected |
|---|---|
| Never serve stale | Unusable during routine link outages; defeats the purpose of a proxy |
| Serve stale indefinitely | Unsafe; can route to deregistered subsystems or enforce revoked policy |
| Uniform 5-minute limit across all classifications | Under-protects restricted |
| Explicit human approval required to serve beyond 5 min | Adds latency incompatible with orbital operations; better to fail closed |

## References

· QM-TS-001 §6.1.3 (Health polling), §13.1.3 (Orbital proxy), §14.1.3 (Edge/orbital topology)
· ADR-0005 (Kill-switch unavailability — related fail-safe nuance)
