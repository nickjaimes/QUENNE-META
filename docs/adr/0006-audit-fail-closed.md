# ADR-0006 — Audit Ledger Unavailability → Fail-Closed

**Status:** ✅ Accepted
**Date:** 2026-12-06
**Deciders:** N. Santiago
**Related:** QM-TS-001 §6.8, §12.1, INV-2, INV-3

## Context

The Audit Ledger (§6.8) is the record of every decision and action. Two invariants are central:

· **INV-2:** Every Task produces exactly one task.admit or task.deny audit entry.
· **INV-3:** Every subsystem invocation produces subsystem.invoke and subsystem.result audit entries.

If the Audit Ledger is unavailable, these invariants cannot be satisfied. Two responses are conceivable:

1. **Fail-closed:** deny all tasks until the ledger is writable again. Preserves invariants absolutely. Causes a hard platform outage during any ledger outage.
2. **Fail-open (buffer):** continue executing tasks but buffer audit entries in an in-memory or on-disk queue. Preserves availability but risks losing audit if the buffer fills or the process restarts. Violates INV-2/INV-3 in spirit even if not in letter (entries are delayed, not missing).

## Decision

Fail-closed. If the Audit Ledger cannot accept writes within the configured timeout (audit_timeout_ms, default 100 ms), META MUST deny new tasks and MUST cancel in-flight tasks per the drain policy.

· audit.unavailable fires at critical severity after 5 seconds of write failures.
· Buffer-and-retry is permitted for up to 5 seconds — a short grace window that survives transient network blips without failing open in substance.
· No persistent spool in v1.0. A crash during the grace window loses the buffered entries; the ledger will show a gap, and audit.chain.broken will fire on restart.
· Restricted tenant exception: none. All tenants fail closed uniformly.
· Test: chaos scenario "kill audit shard → all tasks denied within 5 s" is a release blocker (§16.3).

## Consequences

**Positive**

· The audit ledger is authoritative; there is no scenario in which work is recorded as having happened but is not auditable.
· Simplifies the recovery story: either an action happened and is in the ledger, or it didn't happen.
· Aligns with the broader fail-closed principle in §4.7.

**Negative**

· Audit backend becomes a hard availability dependency for the entire platform.
· No offline mode; disconnected orbital proxies must also fail closed for audit (with local buffering as a bounded exception — see below).

**Neutral**

· Orbital proxies (§14.1.3) MAY buffer up to a bounded size (default 10,000 entries) with audit.dropped counter. If the buffer overflows, tasks are denied. This is a narrow, audited exception to fail-closed for disconnected nodes; the buffer is flushed on reconnect and any loss is recorded.

## Alternatives Considered

| Alternative | Why rejected |
|---|---|
| Fail-open with in-memory buffer | Violates INV-2/INV-3 in spirit; loss on crash is silent |
| Fail-open with persistent spool | Adds a stateful component to the critical path; introduces its own failure modes |
| Per-tenant fail-open policy | Inconsistent audit trail; ungovernable |
| Buffer-only (no fail-closed) | Equivalent to fail-open; not acceptable |
| Async audit with "best effort" semantics | Undermines the entire premise of the ledger |

## References

· QM-TS-001 §6.8 (Audit Ledger), §12.1 (Failure matrix), INV-2, INV-3
· ADR-0005 (Kill-switch — contrast: fail-open chosen there for different reasons)
