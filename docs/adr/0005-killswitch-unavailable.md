# ADR-0005 — Kill-Switch Controller Unavailability Behavior

**Status:** ✅ Accepted
**Date:** 2026-12-06
**Deciders:** N. Santiago
**Related:** QM-TS-001 §6.7, §12.1, §12.2

## Context

The Kill-Switch Controller (§6.7) provides scoped containment: global, domain, subsystem, capability. By design, engagement takes effect within 1 second (INV-9), and disengagement is explicit. The controller's state propagates through the State Bus.

Failure scenario: the Kill-Switch Controller or its underlying State Bus becomes unavailable. What should the system do?

Two intuitive options:

· **Fail-safe = "treat everything as killed":** Block all work until the controller is back. Guarantees no untoward action, but a controller outage becomes a global outage of the platform — catastrophic for availability.
· **Fail-open = "serve last-known state":** Continue with the last cached kill-switch state for a bounded window. Preserves availability but risks a task running that the operator wanted killed, if the engagement happened during the outage.

Contrast this with policy and audit, which fail closed (§6.5.6, §12.1). The distinction is that policy and audit failing closed affects only new tasks (they're gated); kill-switch failing closed affects everything (it's global).

## Decision

The Kill-Switch Controller serves its last-known state, with the following safeguards:

1. Last-known state cached locally on every META replica, with monotonic sequence numbers.
2. **Bounds:** serve last-known state for at most 10 minutes without a controller heartbeat, then escalate.
3. **Heartbeat requirement:** the controller MUST publish a heartbeat every 1 s via State Bus; 10 consecutive missed heartbeats trigger the staleness clock.
4. **Alerting:** killswitch.controller.unavailable fires at critical severity after 30 s.
5. **Manual override:** admins can force a kill-switch state via POST /v1/killswitch/{scope}?manual=true even when the controller is down; the API writes directly to the State Bus.
6. **Automatic re-sync:** upon controller recovery, the controller's authoritative state overwrites any stale cached state; a "state was diverged" audit entry is emitted if the manual state differs.

Fail-open is chosen only for this component because a kill-switch outage must not cascade into a platform outage. All other governance components (policy, audit) remain fail-closed.

## Consequences

**Positive**

· A kill-switch controller outage does not become a platform outage.
· Operators can always manually engage the kill-switch during an outage.
· Divergence is tracked and audited on recovery.

**Negative**

· A 10-minute window exists during which a task could run against the last-known (possibly stale) state.
· The manual override path bypasses the controller — it must be treated as a high-privilege action and requires step-up MFA.
· Requires careful re-sync logic to avoid flapping state after recovery.

**Neutral**

· Orbital proxies have a longer staleness window per ADR-0004 (10 min vs 5 min) — consistent with the broader orbital posture.

## Alternatives Considered

| Alternative | Why rejected |
|---|---|
| Fail-closed (treat as engaged) | Converts a controller outage into a platform-wide outage; unacceptable |
| Serve stale indefinitely | Unsafe; bounded window is necessary |
| No manual override | Removes operator capability precisely when most needed |
| External authoritative store for kill-switch state (e.g., dedicated etcd cluster) | Rejected for v1.0, but flagged as a candidate hardening path for v1.1 if controller flakiness proves problematic in production |

## References

· QM-TS-001 §6.7 (Kill-Switch Controller), §12.1 (Failure matrix), §12.2 (SLOs)
· ADR-0006 (Audit fail-closed — contrast)
· ADR-0004 (Orbital staleness — related posture)
