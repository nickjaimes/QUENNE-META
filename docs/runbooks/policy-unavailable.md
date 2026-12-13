# Runbook — Policy Engine Unavailable

**Applies to:** QUENNE-META Policy Engine (§6.5)
**Sources:** QM-TS-001 §6.5.6, §6.5.7, §12.1, §12.3, §15.4, §16.3, Appendix A; INV-6

## What this is

The Policy Engine cannot be reached, cannot evaluate, or is serving an
invalid bundle. By design this is **fail-closed** (INV-6): while policy is
unavailable, META denies the work policy would have governed. The platform
going quiet is the safety property working — the incident is the outage
underneath it, not the denials.

The three filed shapes of this incident (§6.5.6, Appendix A):

| Condition | Client sees | Notes |
|---|---|---|
| Engine unreachable beyond `policy_timeout_ms` (default 200 ms) | `503 POLICY_UNAVAILABLE` | Deny, with an audit entry emitted |
| Evaluation error | `503 POLICY_ERROR` | Deny; audit entry includes the error class |
| Bundle signature invalid | All requests denied | `policy.bundle.invalid` critical alert fires |

## How you know it is happening

- Task submissions and step dispatches return `503 POLICY_UNAVAILABLE` or
  `503 POLICY_ERROR` instead of decisions.
- Per §12.1, an alert fires after **30 s** of Policy Engine unavailability.
- Metrics (§6.9.3): `quenne_meta_policy_decisions_total{decision,hook}` stops
  recording allows; `quenne_meta_policy_eval_ms_bucket` goes quiet (SLO:
  policy eval p99 ≤ 10 ms, §12.2).
- The chaos expectation (§16.3) is the reference behaviour: *kill the Policy
  Engine → requests denied within 30 s; alert fires.* If denials are **not**
  happening, that is a second, worse incident — escalate immediately.

## First actions

1. **Confirm it is policy.** Check that the error code is
   `POLICY_UNAVAILABLE` / `POLICY_ERROR` (not `POLICY_DENIED` — a `403`
   denial is policy working normally, not this incident).
2. **Check the policy workload.** In Kubernetes:
   `kubectl -n quenne-meta rollout status deploy/policy`
   (the OPA deployment runs 2 replicas; config key `policy.backend`,
   `policy.timeout_ms`, `policy.bundle_source` — §14.3).
3. **Check the bundle.** Look in the audit ledger for `policy.bundle.loaded`
   and `policy.bundle.invalid` (Appendix B). An invalid signature denies
   everything until a valid signed bundle is in place — bundles are signed
   by an authorized key and distributed via the OPA bundle API or a signed
   OCI artifact (§6.5.7).

## Restoring service — the filed paths, in order

1. **Restore the engine.** Policy unavailability recovers by auto-retry
   (§12.1). Restart or roll the policy workload if it is stuck; readiness
   returning is what matters, because every evaluation is a fresh call.
2. **Roll back a bad bundle.** Bundle rollout is staged (5% → 25% → 100%)
   with automatic rollback on a `policy.alert` rate regression (§6.5.7), and
   automatic rollback on an error-rate regression of > 1% absolute over
   5 minutes (§15.4). For a compromised bundle, disaster recovery is
   **rollback to the previous signed bundle, RTO 30 s** (§12.3). Policy
   bundles are version-controlled in git; restore by pinning the bundle
   version (§14.5).
3. **Only if the business cannot wait: the bypass.** An operator MAY grant a
   time-bounded bypass via `POST /v1/policy/bypass` — **admin only, maximum
   15 minutes, always audited with a reason** (§6.5.6; audit action
   `policy.bypass.granted`). A bypass is a conscious, recorded suspension of
   the fail-closed rule, not a repair. Note its expiry when you open it.

Never edit a bundle to make the error go away, and never widen the bypass
beyond the 15-minute bound — open a second, separately audited bypass only
if the first expires with the engine still down.

## End condition

This incident is over when **all** of the following hold:

- The Policy Engine is answering evaluations inside `policy_timeout_ms`
  again, and `POLICY_UNAVAILABLE` / `POLICY_ERROR` responses have stopped.
- `quenne_meta_policy_decisions_total` is recording normal decisions again,
  with policy eval p99 back inside its ≤ 10 ms SLO (§12.2).
- Any bundle involved has been replaced by a valid signed bundle
  (`policy.bundle.loaded` in the ledger, no `policy.bundle.invalid`).
- Any bypass granted during the incident has expired or been closed, and
  its `policy.bypass.granted` audit entry carries its reason.

## After it ends

- The denials during the outage are already audited (every
  `POLICY_UNAVAILABLE` deny emits an entry, §6.5.6) — the record of what was
  refused, and why, is complete by construction.
- If a bundle caused it, hold that bundle version out of the staged rollout
  until its signature or content fault is explained.
