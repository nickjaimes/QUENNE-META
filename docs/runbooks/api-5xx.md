# Runbook — API 5xx Errors

**Applies to:** QUENNE-META control-plane API (`/v1/*`, REST :8080 / gRPC :9090)
**Sources:** QM-TS-001 §9.5, §12.1, §12.2, §10.4, §10.5, §15.4, Appendix A; deploy/k8s/README.md

## What this is

Clients are receiving 5xx responses from the META API. A 5xx is never a
client problem by itself — each code names the component that failed. Your
first job is to read the error code, not to restart things.

The yardstick is the filed SLO: **API availability 99.95% over 30 days**
(§12.2), with control-plane overhead p99 ≤ 50 ms (§13.1).

## How you know it is happening

- Error responses carry the filed error envelope (§9.5): `error.code`,
  `error.message`, `error.trace_id`.
- The 5xx codes in the registry (Appendix A) and what each one means:

| HTTP | Code | Failing component |
|---|---|---|
| 500 | `INTERNAL` | Unexpected error in META itself |
| 502 | `SUBSYSTEM_UNAVAILABLE` | Subsystem unhealthy / unreachable |
| 502 | `SUBSYSTEM_ERROR` | Subsystem returned ERROR |
| 503 | `POLICY_UNAVAILABLE` | Policy Engine unreachable — fail-closed path (use [policy-unavailable.md](policy-unavailable.md)) |
| 503 | `POLICY_ERROR` | Policy evaluation error — fail-closed path |
| 503 | `REGISTRY_STALE` | Registry snapshot older than `registry.cache_staleness_s` (default 60 s) |
| 503 | `AUDIT_UNAVAILABLE` | Audit Ledger not writable — fail-closed (see [audit-chain-broken.md](audit-chain-broken.md) if integrity is also in question) |
| 504 | `TIMEOUT` | A step exceeded its latency constraint |

- Metrics (§6.9.3): `quenne_meta_tasks_total{status,capability,tenant}`,
  `quenne_meta_subsystem_health{subsystem,state}`.
- Logs are structured JSON correlated by `trace_id` (§6.9.5); error spans
  are sampled at 100% (§6.9.4).

## First actions

1. **Name the dominant code.** Group recent error responses by `error.code`.
   The runbook branch is chosen by the code, not by the volume.
2. **Check the API's own health endpoints:** `GET /v1/healthz` (liveness),
   `GET /v1/readyz` (readiness), `GET /v1/version` (build metadata) (§9.3).
   In Kubernetes, the smoke test in deploy/k8s/README.md applies:
   `kubectl -n quenne-meta port-forward svc/api 8080:80` then
   `curl -sf http://localhost:8080/v1/healthz`.
3. **Check rollout state** for every control-plane workload:
   `kubectl -n quenne-meta rollout status deploy/api` (and `router`,
   `scheduler`, `policy`, `hitl`, `statefulset/statebus`,
   `statefulset/audit`) per deploy/k8s/README.md.
4. **If the surge follows a deploy, roll back.** Every release supports
   blue/green rollback in ≤ 5 minutes (§15.4): pin the previous image tag
   per component in `kustomization.yaml` and re-apply
   (deploy/k8s/README.md, "Upgrade").

## Then, by dominant code — the filed behaviour (§12.1)

| Cause | Filed behaviour while it lasts | Filed recovery |
|---|---|---|
| Registry unavailable | Router serves cached snapshot ≤ 60 s; beyond that, `503 REGISTRY_STALE` | Auto-retry with backoff; alert after 120 s |
| Scheduler unavailable | Tasks queue at the API (`202` + `status: QUEUED`) | Auto-restart |
| State Bus unavailable | State-dependent tasks denied; stateless tasks continue | Auto-reconnect |
| HITL Gateway unavailable | `require_approval` tasks queue; all others continue | Out-of-band approver notification |
| Subsystem timeout / error | Step fails; retried per §10.5 (max 2 attempts, only on `TIMEOUT` and `SUBSYSTEM_ERROR`, backoff 200 ms / 800 ms, stable `invocation_id`) | Circuit breaker (§10.4): 5 consecutive failures open it; after 30 s a single half-open probe decides |
| Policy / Audit 503s | Fail-closed by design — these are governance working as specified, not API faults | Follow the dedicated runbooks |

Do not "fix" a fail-closed 503 by forcing traffic through. `POLICY_UNAVAILABLE`
and `AUDIT_UNAVAILABLE` mean the platform is refusing work it cannot govern
or cannot record (INV-2, INV-3, INV-6).

## End condition

This incident is over when **all** of the following hold:

- The API's 5xx rate has returned to its normal near-zero level and the
  availability SLO (§12.2) is no longer being consumed by this event.
- `healthz` and `readyz` pass on every API replica, and every workload
  reports a completed rollout.
- The triggering component has completed its filed recovery — e.g. the
  circuit breaker is CLOSED again after a successful half-open probe, the
  registry snapshot is younger than 60 s, or the rollback is fully rolled out.

## After it ends

- Keep the `trace_id`s of the worst errors with the incident record; every
  task's audit entries (`task.admit` / `task.deny` / `task.fail`) are already
  in the ledger (§6.8) — no reconstruction is needed.
- If a deploy caused it, the rolled-back release does not go out again until
  the cause is understood; rollback is the mitigation, not the fix.
