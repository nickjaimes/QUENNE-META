# Runbook — Registry Stale

**Applies to:** QUENNE-META Capability Registry (§6.1) — the Router's cached
snapshot in the core, and the local registry cache on edge/orbital proxies
**Sources:** QM-TS-001 §6.1.3, §9.5, §12.1, §14.1.2, §14.1.3, §14.3, §14.5,
Appendix A; ADR-0004; ADR-0005

## What this is

A registry view has grown too old to trust, and META is refusing work rather
than planning from it: clients and tasks are receiving
**`503 REGISTRY_STALE`** (Appendix A: "Snapshot exceeds staleness").

It happens in two filed shapes, and they run on different clocks:

- **In the core**, the Registry is unreachable and the Router's cached
  snapshot has aged past `registry.cache_staleness_s` (**default 60 s**,
  §14.3).
- **On an edge/orbital proxy**, the link to the core is down and the proxy's
  local cache has aged past the per-classification limits of ADR-0004.

In both shapes the denial is the design working as filed — a stale snapshot
can name a subsystem that has since been deregistered, or pair with policy
that has since been revoked (ADR-0004). Do not "fix" it by forcing the node
to serve what it cannot verify as current.

## How you know it is happening

- Error responses carry the filed error envelope (§9.5): `error.code` =
  `REGISTRY_STALE`, with `error.message` and `error.trace_id`. Logs are
  structured JSON correlated by `trace_id` (§6.9.5).
- ADR-0004 names a **`registry.stale`** metric, incremented while a proxy
  serves public tasks from an over-age cache. Note plainly: §6.9.3's
  normative metric list does not carry a registry-staleness metric, so
  `registry.stale` is the only filed name for this signal.
- In the core, the filed alert for a registry outage fires **after 120 s**
  (§12.1). No alert or paging threshold is filed for the proxy case — the
  per-classification clocks below are the filed signals there.

## The two clocks

**Core — Router cache (§12.1, §14.3)**

| Snapshot age | Filed behaviour |
|---|---|
| ≤ 60 s (`registry.cache_staleness_s`) | Router plans from the cached snapshot |
| > 60 s | `503 REGISTRY_STALE` |
| Recovery | Auto-retry with backoff; alert after 120 s |

The Registry itself is globally replicated with **≤ 2 s convergence**
(event-log based, §14.1.2), and its health is polled every 15 s by default
(`registry.health_interval_s`, §6.1.3) — so a core incident is the Registry
or its replication being down, not ordinary lag.

**Edge/orbital proxy — local cache (ADR-0004, §14.1.3)**

Default maximum staleness: **5 minutes (300 s)**, tuned per node as
`max_staleness_s`.

| Classification | Filed behaviour as the cache ages |
|---|---|
| `public` | MAY serve from cache indefinitely; `registry.stale` incremented |
| `internal`, `confidential` | MUST deny with `503 REGISTRY_STALE` after 5 minutes |
| `restricted` | MUST deny after **60 seconds** |
| Kill-switch state | Treated as **engaged** after 10 minutes of staleness, until a heartbeat confirms otherwise |

Operators MAY tune `max_staleness_s` per node, but MUST NOT exceed
**15 minutes** for any classification above `public`. ADR-0004 does not
cover deep-space nodes (lunar, Mars); those need a per-deployment override,
not this runbook's numbers.

## First actions

1. **Name the shape.** Are the `503 REGISTRY_STALE` responses coming from
   the core API or from a proxy node? The clocks, and therefore the urgency,
   are different — a proxy denies `restricted` work after 60 s, while the
   core serves its cache for the same 60 s before denying anything.
2. **In the core: check the Registry, not the Router.** The Router is
   reporting, correctly, that its snapshot is too old. Check Registry health
   and replication (§6.1.3 polling state; §14.1.2 convergence). The filed
   recovery is **auto-retry with backoff** — freshness returns by itself
   when the Registry does. There is nothing to restart on the Router side.
3. **On a proxy: check the link, and read the clocks.** Establish how long
   the node has been disconnected and which classification windows have
   already closed. `public` traffic continuing is filed behaviour, not a
   fault. Past 10 minutes, plan on the node treating the kill-switch as
   engaged (ADR-0004; the same 10-minute last-known window as ADR-0005).
4. **If the Registry itself must be restored**, its backup is the event
   log: restore replays events (≤ 5 min to rehydrate 10k subsystems,
   §14.5).

## Operator interventions — and their filed limits

ADR-0004 names exactly two interventions for an extended proxy outage.
Both have filed limits that this runbook states rather than solves:

- **Manual cache refresh.** ADR-0004 names it, but the filed work names no
  endpoint or command that performs it: the Registry APIs (§6.1.5 and the
  gRPC contract) expose register / deregister / get / list and heartbeat —
  no refresh operation. In practice a refresh happens when the link is
  restored; if your deployment has a local mechanism, it is not in the
  filed design.
- **`stale_ok=true`.** ADR-0004 permits an explicit `stale_ok=true` flag
  "with elevated audit". The filed work names no role that may set it, no
  approval path, and no expiry. Setting it is therefore a recorded,
  out-of-design operator decision — take it knowing the paper trail is the
  only filed safeguard.

Do not raise `max_staleness_s` past the ADR-0004 ceiling (15 minutes above
`public`) to make the denials stop. That edits the safety bound, not the
incident.

## End condition

This incident is over when **all** of the following hold:

- **Core:** the Registry is reachable again, auto-retry has succeeded, and
  the Router's snapshot is younger than `registry.cache_staleness_s`
  (60 s) — `REGISTRY_STALE` responses have stopped.
- **Proxy:** the link is restored and the proxy's cache has refreshed, so
  snapshot age is back inside the ADR-0004 window for every classification;
  a confirming heartbeat has lifted the fail-safe kill-switch treatment if
  the 10-minute mark was passed; denials have stopped.
- No node is still serving under a manually raised staleness limit.

## After it ends

- The denials are already in the ledger as `task.deny` entries (§6.8) —
  no reconstruction is needed. Keep the `trace_id`s of the worst errors
  with the incident record.
- **Proxy:** check the store-and-forward audit buffer (§14.1.3) forwarded
  on reconnect, and read the `audit.dropped` counter — if it rose, the
  oldest buffered entries were dropped during the outage, and the incident
  record should say so.
- If a `stale_ok=true` flag was set, record who set it and why in the
  incident record, and clear it deliberately: the filed work gives it no
  automatic expiry.
