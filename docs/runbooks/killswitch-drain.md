# Runbook — Kill-Switch Engagement & Drain

**Applies to:** QUENNE-META Kill-Switch Controller (§6.7)
**Sources:** QM-TS-001 §6.7, §6.3.3, §6.3.5, §12.1; ADR-0005; ADR-0007; INV-9

## What this is

You are engaging the kill-switch — or it is already engaged — and work in
the affected scope must **drain**: in-flight tasks brought to a safe stop,
new work refused, until the scope is empty. This runbook covers engaging,
watching the drain, handling a controller outage mid-drain, and knowing
when the drain — not the incident that caused it — is finished.

Engagement is scoped containment (§6.7.2):

| Scope | Effect |
|---|---|
| `global` | All invocations denied |
| `domain:{name}` | All invocations to that domain denied |
| `subsystem:{id}` | All invocations to that subsystem denied |
| `capability:{id}` | All invocations of that capability denied |

Kill-switch state is evaluated by the Policy Engine at admission and at
pre_dispatch, propagates via the State Bus, and takes effect **within 1 s**
(INV-9). Every engagement and release is a **critical audit entry**
(`killswitch.engaged` / `killswitch.released`, Appendix B).

## Engaging

```http
POST /v1/killswitch/{scope}
{
  "reason": "<why — recorded in the audit entry>",
  "drain_mode": "abort" | "complete_current",
  "expires_at": "2026-12-06T12:00:00.000Z"   // optional; default is manual release
}
```

Choose the drain mode by priority (ADR-0007):

- **CRITICAL defaults to `complete_current`** — the current step finishes
  (medical, planetary-defense, orbital, and actuation steps must not be
  frozen mid-motion), new steps are denied. The window is bounded by
  `critical_completion_max_s` (**default 300 s**); past it, the task is
  force-aborted with an emergency audit entry.
- **HIGH and below default to `abort`** — active steps receive `/cancel`
  and tasks fail with `423 KILLSWITCH_ACTIVE`.
- You MAY override CRITICAL to `abort` at engagement time, in the request,
  if the event demands it. That is a per-event decision, never a new default.
- If a CRITICAL task's current step is a **sensitive action** (§6.6.5), it
  does not complete automatically — it routes to the HITL Gateway for a
  human decision (ADR-0007).

The same drain handling applies when the Scheduler itself degrades under
resource exhaustion (§6.3.5): above 80% queue depth, LOW/PREEMPTIBLE work
is rejected with `429`; above 95%, everything except CRITICAL is.

## Watching the drain

- Metric: `quenne_meta_killswitch_active{scope}` (§6.9.3) confirms the
  switch is held; `quenne_meta_scheduler_queue_depth{domain,priority}`
  shows the queues emptying.
- Tasks caught mid-flight end as `task.complete` or `task.fail` in the
  ledger — the drain is auditable task by task (INV-2, INV-3).
- A task that has not terminated by the end of its window (300 s for
  CRITICAL `complete_current`) is force-aborted; confirm its emergency
  audit entry exists.

## If the Kill-Switch Controller goes down mid-drain

This component is the one filed exception to fail-closed (ADR-0005):

- Replicas serve the **last-known state**, cached locally with monotonic
  sequence numbers — the engagement you set stays in force.
- The controller must heartbeat every 1 s over the State Bus; 10 missed
  heartbeats start the staleness clock. Last-known state is served for at
  most **10 minutes** without a heartbeat, then the state escalates.
- `killswitch.controller.unavailable` fires at critical severity after
  **30 s**.
- You can still force a state by hand:
  `POST /v1/killswitch/{scope}?manual=true` writes directly to the State
  Bus. This bypasses the controller, is a **high-privilege action, and
  requires step-up MFA**.
- On controller recovery, the authoritative state overwrites stale caches;
  if a manual state differs, a *"state was diverged"* audit entry is
  emitted. Check for it before trusting the post-recovery picture.

## End condition — the drain is finished when

- **Every task that was in flight in the scope has a terminal audit
  record** (`task.complete` or `task.fail`), including any force-abort at
  the 300 s CRITICAL bound with its emergency entry.
- No new work is being admitted into the scope (admission and pre_dispatch
  are returning `423 KILLSWITCH_ACTIVE`), and the scheduler queues for the
  scope have drained.
- The `killswitch.engaged` audit entry exists with its reason, scope, and
  drain mode.

**The drain ending does not release the switch.** Disengagement is explicit
(ADR-0005): the scope stays contained until an operator releases it with
`DELETE /v1/killswitch/{scope}`, or the `expires_at` set at engagement
passes. Releasing is its own audited decision (`killswitch.released`) and
belongs to whoever owns the incident that caused the engagement.

## After it ends

- Review the HITL queue: any sensitive CRITICAL steps routed to human
  decision during the drain (ADR-0007) still need their decisions, even
  after the drain completes.
- If the controller was unavailable at any point, confirm the re-sync
  happened and read the *"state was diverged"* entry if one was emitted —
  it records exactly where manual and authoritative state parted.
