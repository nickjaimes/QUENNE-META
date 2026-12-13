# Runbook — Audit Chain Broken

**Applies to:** QUENNE-META Audit Ledger (§6.8)
**Sources:** QM-TS-001 §6.8.3–§6.8.6, §12.1, §12.3; ADR-0003; ADR-0006; deploy/k8s/README.md

## What this is

Every audit entry is hash-chained: `hash = sha256(canonical_json(entry))`,
and each entry's `prev_hash` must equal the previous entry's `hash`
(§6.8.3). Verification runs **on every append** (INV-10). A mismatch fires
**`audit.chain.broken` at critical severity**.

Treat this as an **integrity event first and an outage second**. A broken
chain means the record of what the platform did can no longer be fully
trusted past the break — either something tampered with it, or entries were
lost (ADR-0006 names one honest cause: a crash inside the ≤ 5 s buffer
window loses buffered entries, the ledger shows a gap, and
`audit.chain.broken` fires on restart).

While the ledger cannot accept writes, the platform is **fail-closed** by
design (ADR-0006): new tasks are denied (`503 AUDIT_UNAVAILABLE`) and
in-flight tasks are cancelled per the drain policy. `audit.unavailable`
fires at critical severity after 5 seconds of write failures. That refusal
is correct behaviour — do not work around it.

## How you know it is happening

- Alert: `audit.chain.broken` (critical).
- Metric: `quenne_meta_audit_verify_failures_total` (§6.9.3) rising;
  `quenne_meta_audit_entries_total` flat while writes are refused.
- `GET /v1/audit/verify?from_seq=...&to_seq=...` returns a chain integrity
  report (§6.8.6). Verification is also mandatory on restore and on every
  verify request (ADR-0003).

## First actions

1. **Freeze the evidence.** Do not delete, rewrite, compact, or "repair"
   ledger entries. Deleting entries is prohibited outright (§6.8.5);
   retention is by classification (restricted/confidential 400 days,
   internal/public 90 days) and archival is by cold-storage tier.
2. **Record the alert context:** the `seq` range the alert names, the time,
   and whether the platform also reports `audit.unavailable`. Note whether
   an audit StatefulSet restart or crash just happened — that points to the
   ADR-0006 gap cause rather than tampering.
3. **Find the first bad link.** Use `GET /v1/audit/verify` over narrowing
   `from_seq`/`to_seq` ranges to locate the first `seq` whose `prev_hash`
   does not match its predecessor's `hash`. Everything before that `seq` is
   still chain-verified; everything after it is suspect.
4. **Compare against the last anchor.** Anchors `{seq, hash, ts,
   previous_anchor_hash}` are written to WORM storage (S3 Object Lock by
   default; on-chain optional) every 10,000 entries or every 60 minutes,
   whichever comes first (§6.8.4, ADR-0003). The last anchor whose `hash`
   matches the ledger is your last externally witnessed truth.

## Recovery — the filed path

- Disaster recovery for ledger corruption is filed at **RTO 4 h, RPO = last
  anchor** (§12.3).
- If the local ledger must be rebuilt, **re-hydration from the anchor is a
  manual operation** (deploy/k8s/README.md — deleting the audit
  StatefulSet's PVCs destroys the local ledger; the external anchors
  remain). Anchor verification MUST be performed on restore (ADR-0003)
  before the ledger is trusted again.
- In Kubernetes, the audit workload is a StatefulSet (2 replicas, PVC
  50 Gi): `kubectl -n quenne-meta rollout status statefulset/audit`.
- If the break is the ADR-0006 gap (crash in the grace window), there is
  nothing to restore — the buffered entries are gone by design ("no
  persistent spool in v1.0"). The gap itself is the record. Do not fabricate
  replacement entries.

## End condition

This incident is over when **all** of the following hold:

- `GET /v1/audit/verify` reports the chain intact from the last trusted
  anchor through the current head — or, in the gap case, intact on both
  sides of a gap that is fully explained by the ADR-0006 crash window.
- The ledger is accepting appends again and `AUDIT_UNAVAILABLE` denials have
  stopped (fail-closed lifts by itself once writes succeed — ADR-0006).
- `quenne_meta_audit_verify_failures_total` has stopped rising and
  `audit.chain.broken` is cleared.
- The next scheduled anchor after recovery matches the ledger it was
  written from.

## After it ends

- If tampering cannot be ruled out, the incident stays open as a security
  matter even after service recovers; this runbook closes the operational
  side only. The anchor store is the evidence that outlives the platform
  (ADR-0003) — preserve the relevant anchors with the incident record.
- The chaos expectation (§16.3, ADR-0006) — *kill an audit shard → all
  tasks denied within 5 s* — is a release blocker; if this event showed
  tasks being admitted while the ledger was down, file that as a defect
  against the release, not as part of this incident.
