# ADR-0007 — Default Drain Mode for CRITICAL Tasks

**Status:** ✅ Accepted
**Date:** 2026-12-06
**Deciders:** N. Santiago
**Related:** QM-TS-001 §6.3.3, §6.7.4

## Context

When the kill-switch is engaged (§6.7), or the scheduler begins degrading due to resource exhaustion (§6.3.5), tasks in flight must be handled per a drain mode:

· **abort:** cancel all in-flight tasks immediately.
· **complete_current:** allow already-executing steps to finish; deny all new steps.

CRITICAL priority tasks — medical recommendations, planetary-defense responses, orbital maneuvers in progress, physical actuation intents — have a different risk profile than lower-priority tasks. Aborting them mid-execution can leave a physical or medical system in an inconsistent state (e.g., a robotic arm frozen mid-maneuver, a surgery paused mid-step). Completing them carries risk if the kill-switch was engaged for a reason that also affects the critical task.

The question: what should the default drain mode be for CRITICAL tasks when the kill-switch is engaged?

## Decision

Default drain mode for CRITICAL is complete_current, subject to the following conditions:

1. **Atomicity requirement:** a CRITICAL task's steps MUST be designed so that the current step leaves the system in a safe state if subsequent steps are denied. This is enforced by the Subsystem Contract (§7): critical capabilities MUST declare on_interrupt: safe_hold or on_interrupt: complete.
2. **Time bound:** complete_current has a maximum completion window of critical_completion_max_s (default 300 s). Beyond this, forced abort with an emergency audit entry.
3. **Scope override:** an operator MAY override to abort at engagement time via drain_mode: "abort" in the kill-switch request. This is a per-event decision, not a global default.
4. **HIGH and below default to abort.** Only CRITICAL defaults to complete_current.
5. **HITL gate:** if the kill-switch is engaged and a CRITICAL task's current step is a sensitive action (§6.6.5), the task immediately routes to HITL for a human decision — not automatically completed.

## Consequences

**Positive**

· Avoids leaving physical or medical systems in inconsistent states during a kill-switch event.
· Preserves the operator's ability to override at engagement time.
· The on_interrupt declaration makes the safety-of-completion property testable in the conformance suite.

**Negative**

· A CRITICAL task that is genuinely unsafe to complete will still require operator intervention to abort explicitly.
· The critical_completion_max_s window delays full platform containment by up to 5 minutes in the worst case.

**Neutral**

· The alternative — always abort for CRITICAL — is simpler but unsafe for actuation domains.
· The alternative — always complete_current — delays containment unacceptably for lower priorities.

## Alternatives Considered

| Alternative | Why rejected |
|---|---|
| Always abort for CRITICAL | Unsafe for medical, orbital, physical actuation; may leave hardware in undefined state |
| Always complete_current for all priorities | Unacceptably delays containment for NORMAL/LOW workloads |
| No default; require per-task drain mode | Places an impossible configuration burden on task authors; inconsistent behavior |
| Time-bounded complete_current with no override | Removes operator flexibility precisely when needed |
| Route all critical tasks to HITL automatically | Adds latency to every critical task; not all critical tasks are sensitive (e.g., telemetry aggregation) |

## References

· QM-TS-001 §6.3.3 (Priority classes), §6.7.4 (Drain modes), §7 (Subsystem Contract — on_interrupt declaration)
· ADR-0005 (Kill-switch unavailability)
· ADR-0006 (Audit fail-closed)
