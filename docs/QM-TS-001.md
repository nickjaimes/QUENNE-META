# QUENNE-META — Comprehensive Technical Specification

Document ID: QM-TS-001
Version: 1.0.0
Status: Normative — Release Candidate
Classification: Public
License: MIT © Nicolas E. Santiago
Parent ecosystem: QUENNE Stacked Intelligence
Supersedes: QM-TS-001 v0.1.0-draft
Companion documents: QUENNE-META Whitepaper v1.0; README.md; docs/adr/*

---

## 0. Document Control

### 0.1 Revision History

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0-draft | 2026-12-05 | N. Santiago | Initial draft |
| 1.0.0-rc | 2026-12-06 | N. Santiago | Complete normative specification; all components resolved; ADRs accepted |

### 0.2 Conformance Language

The key words MUST, MUST NOT, REQUIRED, SHALL, SHALL NOT, SHOULD, SHOULD NOT, RECOMMENDED, MAY, OPTIONAL in this document are to be interpreted as described in RFC 2119.

### 0.3 Audience

| Audience | Primary sections |
|---|---|
| Subsystem authors | §7, §8, §18 |
| Platform operators / SRE | §6, §12, §13, §14 |
| Security reviewers | §11, §17 |
| Architects | §5, §9, §10 |
| Contributors | §16, §20 |

---

## 1. Purpose & Scope

### 1.1 Purpose

This document specifies the complete technical design of QUENNE-META, the top-level meta-orchestration layer of the QUENNE Stacked Intelligence ecosystem. It defines component boundaries, normative interfaces, data models, wire protocols, algorithms, security posture, reliability semantics, performance objectives, deployment topologies, and conformance requirements sufficient for an independent implementation.

### 1.2 In Scope

· Capability Registry: discovery, health, manifest validation.
· Task Router: deterministic Plan construction.
· Resource Scheduler: cross-domain admission control.
· State & Memory Bus: versioned KV, pub/sub, event log.
· Policy Engine: declarative evaluation at four hooks.
· Human-in-the-Loop (HITL) Gateway: approval workflows.
· Kill-Switch Controller: scoped containment.
· Audit Ledger: tamper-evident record.
· Observability Plane: traces, metrics, logs.
· Subsystem Contract: normative requirements for participation.
· REST and gRPC wire protocols.
· Security model including threat model.
· Reliability semantics under partial failure.
· SLOs, deployment, versioning, testing, compliance mapping.

### 1.3 Out of Scope

· Subsystem-internal implementation (owned by each subsystem repository).
· Model training, fine-tuning, evaluation harnesses.
· Hardware firmware (owned by QUENNE Processor).
· Digital-twin simulation (deferred to QUENNE-SIM).
· Financial settlement (subsystems MAY expose payment.execute; settlement is out of scope).
· UI/UX design (specified as interface requirements only).

### 1.4 Relationship to Other Documents

· The Whitepaper (v1.0) is the motivational and architectural narrative.
· This specification (QM-TS-001) is normative and takes precedence in case of conflict.
· ADRs (docs/adr/) record decisions and their rationale for historical traceability.

---

## 2. Normative References

| Reference | Title | Usage |
|---|---|---|
| RFC 2119 | Key words for requirement levels | Conformance language |
| RFC 4122 | UUID | Identifier format |
| RFC 7230–7235 | HTTP/1.1 | REST transport |
| RFC 8446 | TLS 1.3 | Transport security |
| RFC 9110 | HTTP Semantics | Status codes, methods |
| W3C Trace Context | traceparent, tracestate | Trace propagation |
| W3C PROV | Provenance model | Audit ledger semantics |
| OpenAPI 3.1 | REST description | API contract |
| Protocol Buffers v3 | gRPC payloads | gRPC wire format |
| gRPC | RPC framework | RPC transport |
| SPIFFE | Secure workload identity | Identity model |
| OIDC | OpenID Connect | Client identity |
| OPA | Open Policy Agent (Rego) | Policy engine |
| OpenTelemetry | Observability spec | Traces, metrics, logs |
| JSON Schema 2020-12 | Schema dialect | Data model validation |
| SIGSTORE / Cosign | Supply chain | Release signing |
| CycloneDX | SBOM | Supply chain |
| ISO/IEC 27001 | Information security | Compliance mapping |
| ISO/IEC 42001 | AI management system | Compliance mapping |
| NIST AI RMF 1.0 | AI risk framework | Compliance mapping |
| GDPR | Data protection | Compliance mapping |
| HIPAA | Health data | Compliance mapping (optional) |

---

## 3. Terminology & Conventions

### 3.1 Definitions

| Term | Definition |
|---|---|
| Subsystem | A component exposing at least one Capability via the Subsystem Contract (§7). |
| Capability | A named, versioned unit of work, addressed as {domain}.{verb} (e.g., text.generate). |
| Manifest | A declarative YAML document describing a subsystem (§8.1). |
| Registry | The subsystem service-discovery authority (§6.1). |
| Task | A client request specifying a Capability, payload, and constraints. |
| Plan | A DAG of PlanSteps produced by the Router (§8.3). |
| Step | A single subsystem invocation within a Plan. |
| Invocation | The wire-level execution of a Step against a subsystem. |
| Policy | A declarative rule set evaluated by the Policy Engine (§6.5). |
| Decision | The result of policy evaluation: allow, deny, require_approval, allow_with_constraints. |
| State Bus | The shared context substrate (§6.4). |
| HITL Gateway | The human approval service (§6.6). |
| Kill-Switch | The containment controller (§6.7). |
| Audit Ledger | The append-only, Merkle-chained record (§6.8). |
| Trace | A distributed trace rooted at Task submission. |
| Control Plane | META's own components. |
| Data Plane | Payload flow between META and subsystems. |
| Domain | A resource classification: edge, cloud, orbital, swarm. |
| Tenant | An organizational boundary for quotas and audit. |
| Fail-closed | Deny on ambiguity or dependency failure. |

### 3.2 Conventions

· All timestamps are RFC 3339 / ISO 8601 UTC with millisecond precision (e.g., 2026-12-06T10:25:01.221Z).
· All identifiers use one of the following prefixes: tsk_ (task), pln_ (plan), inv_ (invocation), apr_ (approval), tkn_ (token), followed by 26 lowercase base32 characters (ULID-compatible). A trace_id is a 32-hex-character W3C value.
· JSON payloads use UTF-8; Content-Type: application/json; charset=utf-8.
· Field names are snake_case in JSON and camelCase in gRPC (protobuf canonical translation).
· Timeouts are expressed in milliseconds unless suffixed (s, m).

### 3.3 Identifier Formats

| Prefix | Format | Example |
|---|---|---|
| tsk_ | ULID | tsk_01hx8z9c7e0ka3v5r2n7wq3bmt |
| pln_ | ULID | pln_01hx8z9c7e0ka3v5r2n7wq3bmu |
| inv_ | ULID | inv_01hx8z9c7e0ka3v5r2n7wq3bmv |
| apr_ | ULID | apr_01hx8z9c7e0ka3v5r2n7wq3bmw |
| trace_id | 32 hex chars | 4bf92f3577b34da6a3ce929d0e0e4736 |
| span_id | 16 hex chars | 00f067aa0ba902b7 |
| subsystem_id | {name}@{version} | quenne-llm@1.4.0 |

---

## 4. System Context & Actors

### 4.1 Actors

| Actor | Interface | Role |
|---|---|---|
| Client application | REST / gRPC / SDK | Submits Tasks |
| Subsystem | mTLS RPC | Executes capability |
| Operator / SRE | Admin API, CLI | Manages registry, kill-switch, quotas |
| Approver | Approval API / UI | Decides HITL requests |
| Auditor | Read-only audit API | Reviews decisions |
| Policy author | Rego commit → CI | Maintains policy bundles |
| External IdP | OIDC | Issues client tokens |
| SPIFFE trust domain | Workload identity | Issues subsystem identities |

### 4.2 Context Diagram

```
   Clients ──┐                                        ┌── Operators
             │                                        │
             ▼                                        ▼
        ┌─────────────────────────────────────────────────┐
        │             QUENNE-META Control Plane           │
        │  API · Router · Scheduler · Policy · HITL       │
        │  Registry · State Bus · Audit · Observability   │
        └────┬──────────────┬──────────────┬──────────────┘
             │              │              │
             ▼              ▼              ▼
       Subsystems    State Backend    Telemetry Backend
       (mTLS RPC)    (Redis/NATS)     (OTel Collector)
```

### 4.3 Trust Boundaries

| Boundary | Trust transition |
|---|---|
| Client ↔ META API | Untrusted → trusted; OIDC required |
| META ↔ Subsystem | Mutually authenticated; SPIFFE mTLS |
| META ↔ State Backend | Authenticated service; encryption in transit |
| META ↔ Policy Bundle | Signed bundle; verified on load |
| META ↔ Audit Anchor | Write-only credential; WORM store |
| Approver ↔ Approval API | OIDC + step-up MFA for sensitive actions |

---

## 5. Architectural Overview

### 5.1 Layered Architecture

```
┌────────────────────────────────────────────────────────────────┐
│ L4 · Interface                                                 │
│   REST API · gRPC API · Python SDK · TypeScript SDK · CLI      │
├────────────────────────────────────────────────────────────────┤
│ L3 · Orchestration                                             │
│   Capability Registry · Task Router · Resource Scheduler       │
├────────────────────────────────────────────────────────────────┤
│ L2 · Governance                                                │
│   Policy Engine · HITL Gateway · Kill-Switch · Audit Ledger    │
├────────────────────────────────────────────────────────────────┤
│ L1 · Fabric                                                    │
│   State & Memory Bus · Context Protocol                        │
├────────────────────────────────────────────────────────────────┤
│ L0 · Observability                                             │
│   Traces · Metrics · Structured Logs · Health                  │
└────────────────────────────────────────────────────────────────┘
```

Layering rule: A component at layer N MAY call components at layers < N and at the same layer with declared dependencies (see §5.4). A component MUST NOT call upward.

### 5.2 Control Plane vs Data Plane

| Aspect | Control Plane | Data Plane |
|---|---|---|
| Traffic | Task metadata, plans, policy, audit | Subsystem payloads |
| Latency target | p99 ≤ 50 ms | Bounded by capability QoS |
| Scaling | Stateless horizontal | Per-subsystem |
| Failure isolation | Circuit breakers per component | Per subsystem |

Payloads do not transit through META by default; the router dispatches invocation requests and subsystems return results to META, which relays them to the client. Large payloads (>256 KiB) SHOULD use the Object Handoff pattern (§9.6).

### 5.3 Canonical Task Lifecycle

```
   Client                 META                                    Subsystem
     │                      │                                          │
     │──submit task────────▶│                                          │
     │                      │─registry.find(capability)──▶Registry     │
     │                      │◀──candidates─────────────────            │
     │                      │─policy.admission()──▶Policy               │
     │                      │◀──allow──                                 │
     │                      │─scheduler.admit()──▶Scheduler             │
     │                      │◀──admitted──                             │
     │                      │─audit(task.admit)──▶Ledger                │
     │                      │─policy.pre_dispatch()──▶Policy            │
     │                      │◀──allow──                                 │
     │                      │──────────────────invoke──────────────────▶│
     │                      │                                          │ │
     │                      │◀─────────────────result───────────────────│
     │                      │─policy.post_result()──▶Policy             │
     │                      │─audit(subsystem.result)──▶Ledger          │
     │◀──result, trace_id───│                                          │
```

### 5.4 Component Dependency Matrix

Rows depend on columns (→ = synchronous call; ⇒ = asynchronous event).

```
            Registry Router Scheduler StateBus Policy HITL Audit OTel
API            →       →       —         —       →      →     —     →
Registry       —       —       —         ⇒       —      —     ⇒     →
Router         →       —       →         —       →      —     ⇒     →
Scheduler      →       —       —         ⇒       →      —     ⇒     →
Policy         →       —       —         —       —      →     ⇒     →
HITL           —       —       —         ⇒       —      —     ⇒     →
KillSwitch     —       —       —         ⇒       ⇒      —     ⇒     →
Audit          —       —       —         ⇒       —      —     —     →
```

### 5.5 Design Invariants (Normative)

| ID | Invariant |
|---|---|
| INV-1 | No subsystem invocation occurs without a Policy decision of allow or allow_with_constraints. |
| INV-2 | Every Task produces exactly one audit entry for task.admit or task.deny. |
| INV-3 | Every subsystem invocation produces subsystem.invoke and subsystem.result audit entries. |
| INV-4 | Every audit entry contains a trace_id matching the originating Task. |
| INV-5 | State Bus writes are monotonically versioned per key. |
| INV-6 | If the Policy Engine is unreachable, requests requiring policy are denied. |
| INV-7 | Every subsystem call is mTLS-authenticated and carries traceparent. |
| INV-8 | Router plans are deterministic given identical registry snapshot and task input. |
| INV-9 | Kill-switch engagement at any scope takes effect within one scheduler interval (≤1s). |
| INV-10 | Audit entries are hash-chained; the chain is verified on every append. |

---

## 6. Component Specifications

### 6.1 Capability Registry

#### 6.1.1 Responsibility

Maintains the authoritative set of registered subsystems, their manifests, and health state. Serves as the sole source of capability lookup for the Router.

#### 6.1.2 State Machine

```
     ┌─────────────┐   register    ┌──────────────┐
     │  ABSENT     │──────────────▶│  HEALTHY     │
     └─────────────┘               └──────┬───────┘
                                          │ 3× missed heartbeat
                                          ▼
                                   ┌──────────────┐
                                   │  DEGRADED    │
                                   └──────┬───────┘
                                          │ 3× more missed
                                          ▼
                                   ┌──────────────┐
                                   │ UNAVAILABLE  │
                                   └──────┬───────┘
                                          │ heartbeat received
                                          ▼
                                     (HEALTHY)
```

#### 6.1.3 Health Polling

· Default interval: 15s (configurable via registry.health_interval_s).
· HTTP GET {manifest.interfaces.health} with mTLS; expected HTTP 200 with JSON body {"status":"ok"} or {"status":"degraded","reason":"..."}.
· Timeout: 3s. Failures count toward the health thresholds above.
· HEALTHY → DEGRADED: 3 consecutive failures.
· DEGRADED → UNAVAILABLE: 3 additional consecutive failures (total 6).
· Recovery requires 2 consecutive successes (hysteresis).

#### 6.1.4 Manifest Validation

· Manifests MUST validate against JSON Schema manifest-1.0.json (§8.1).
· Manifest name MUST be unique per major version within a tenant.
· Registering a manifest with the same {name}@{major} as an existing entry MUST return 409 VERSION_CONFLICT unless ?force=true is supplied by an admin (audited).

#### 6.1.5 Registry API (Internal RPC)

| Method | Path | Description |
|---|---|---|
| GET | /internal/registry/lookup | ?capability=text.generate&version=1.x → list of candidates |
| GET | /internal/registry/subsystems/{id} | Retrieve record |
| POST | /internal/registry/subsystems/{id}/heartbeat | Update heartbeat |

External-facing registry administration is exposed via §9.4.

#### 6.1.6 Data Model

```json
{
  "subsystem_id": "quenne-llm@1.4.0",
  "manifest": { "...": "verbatim §8.1" },
  "state": "HEALTHY",
  "registered_at": "2026-12-01T08:00:00.000Z",
  "last_heartbeat": "2026-12-06T10:22:31.000Z",
  "consecutive_failures": 0,
  "stats_1h": { "invocations": 4021, "p50_ms": 312, "p99_ms": 1180, "error_rate": 0.0012 }
}
```

---

### 6.2 Task Router

#### 6.2.1 Responsibility

Translate a Task into a deterministic Plan (§8.3). Selects the best-fit subsystem per step based on scoring, and optionally decomposes multi-capability tasks.

#### 6.2.2 Inputs

· Task request (§8.2)
· Registry snapshot (immutable view; pinned for the duration of a plan)
· Policy admission decision (§6.5)

#### 6.2.3 Scoring Function (Normative)

Given candidate (s, c) where s is a SubsystemRecord and c is a capability entry, and task t:

```
score(s, c, t) = w_l · latency(c) + w_c · cost(s, c) + w_h · health(s) + w_a · affinity(s, t)

latency(c)   = clamp(1 − c.qos.p99_ms / 5000, 0, 1)         # 0..1, lower p99 = higher score
cost(s, c)   = clamp(1 − c.cost_model.price_per_unit / 1e-3, 0, 1)   # 0..1
health(s)    = 1.0 if HEALTHY; 0.4 if DEGRADED; 0.0 if UNAVAILABLE (never routed)
affinity(s,t)= 1.0 if t.preferred_subsystem == s.id else 0.5

Default weights (configurable):  w_l=0.4, w_c=0.3, w_h=0.2, w_a=0.1
```

Tie-breaking (normative): Candidates are sorted by (−score, subsystem_id) lexicographically ascending. Two runs on identical input MUST produce identical output.

#### 6.2.4 Decomposition

If the task specifies decomposition: auto and no single subsystem provides all required capabilities, the Router MAY:

1. Compute the set of required capabilities (t.requires).
2. For each required capability, select the best candidate.
3. Build a DAG based on declared dependencies (t.depends), or a linear chain if unspecified.

Determinism requirement: Decomposition MUST be rule-based. An LLM-driven decomposer MAY be added in v1.1 as an opt-in feature, subject to an ADR and a determinism attestation mechanism (frozen prompts + temperature 0 + recorded plan hash).

#### 6.2.5 Plan Construction

```
function plan(task, registry, policy_decision):
    assert policy_decision.decision in {allow, allow_with_constraints}
    pinned = registry.snapshot()
    if task.requires:
        return build_dag(task, pinned)
    candidates = pinned.find_capability(task.capability, task.version)
    if candidates is empty:
        raise NoCapabilityError(task.capability)
    eligible = [c for c in candidates if policy.eligible(task, c)]
    if eligible is empty:
        raise PolicyIneligibleError(task.capability)
    best = max(eligible, key=lambda x: (score(x), x.subsystem_id))
    return single_step_plan(best)
```

#### 6.2.6 Plan Result

The Plan includes:

· plan_id, task_id, trace_id
· steps[]: step_id, capability, subsystem, depends_on[], constraints, policy_hooks[]
· plan_hash: SHA-256 over canonicalized plan JSON (enables determinism verification and caching)

---

### 6.3 Resource Scheduler

#### 6.3.1 Responsibility

Perform admission control on Plans against per-domain resource pools and per-tenant quotas.

#### 6.3.2 Domains & Resources

| Domain | Resources | Default pool |
|---|---|---|
| cloud | compute, memory_gb, egress_mbps | 100 / 4000 / 10000 |
| edge | compute, memory_gb, egress_mbps | 20 / 200 / 500 |
| orbital | compute, memory_gb, egress_mbps, energy_class | 5 / 50 / 50 / medium |
| swarm | compute, memory_gb | 50 / 100 |

Pools are configured per deployment; defaults above are typical single-region values.

#### 6.3.3 Priority Classes

| Class | Weight | Preemptible by |
|---|---|---|
| CRITICAL | 8 | never |
| HIGH | 4 | CRITICAL |
| NORMAL | 2 | CRITICAL, HIGH |
| LOW | 1 | CRITICAL, HIGH, NORMAL |
| PREEMPTIBLE | 1 | any |

#### 6.3.4 Admission Algorithm

```
function admit(plan, pools, used, quotas, tenant):
    demand = {}
    for step in plan.steps:
        rec = registry.get(step.subsystem)
        d   = rec.manifest.domain
        req = step_resource_demand(step, rec)
        demand[d] = add(demand.get(d, {}), req)

    for d, need in demand.items():
        for r, amt in need.items():
            if used[d][r] + amt > pools[d][r]:
                return QUEUED(reason=f"{d}.{r} exhausted", retry_after=backoff())
            if quotas[tenant][d][r] + amt > quotas[tenant][d].cap[r]:
                return DENIED(reason="tenant quota exceeded")

    for d, need in demand.items():
        for r, amt in need.items():
            used[d][r] += amt
    return ADMITTED(reservation_token=uuid4())
```

#### 6.3.5 Backpressure

· Queue depth > 80% of max_queue: reject new LOW/PREEMPTIBLE with 429.
· Queue depth > 95%: reject all except CRITICAL with 429.
· Retry-After header: exponential backoff min(2^k × 100 ms, 30 s).

#### 6.3.6 Reservation Release

Reservations MUST be released on Plan completion, failure, or timeout. A reaper job releases orphaned reservations older than 2 × plan_deadline.

---

### 6.4 State & Memory Bus

#### 6.4.1 Responsibility

Provide shared context across subsystems: versioned KV, pub/sub, and an append-only event log.

#### 6.4.2 Namespaces

```
quenne.<subsystem>.<domain>.<key>
```

Examples:

· quenne.llm.session.abc123
· quenne.formica.swarm.region-eu-1
· quenne.medical.patient.7f3a2

Writes MUST specify a namespace; writes outside the writer's namespace require admin role.

#### 6.4.3 Entry Schema (Normative)

```json
{
  "key": "quenne.llm.session.abc123",
  "value": { "...": "arbitrary JSON" },
  "version": 4,
  "writer": "spiffe://quenne/llm",
  "ts": "2026-12-06T10:25:01.221Z",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "classification": "internal"
}
```

#### 6.4.4 Consistency

| Operation | Guarantee |
|---|---|
| KV read | Read-your-writes within a trace (sticky shard by trace_id hash) |
| KV write | Optimistic concurrency via expected_version |
| Pub/sub | At-least-once; ordering per-topic by monotonic sequence |
| Event log | Append-only; strictly ordered per shard |

#### 6.4.5 TTL

Entries MAY carry a ttl_s; expired entries return null on read and emit state.expire event. Default TTL: none (persistent). Recommended for session state: 3600s.

#### 6.4.6 Backends

| Backend | Suitability |
|---|---|
| memory | Development only |
| redis | Default single-region |
| nats | High-throughput pub/sub; JetStream for log |
| etcd | Strong consistency required |

Backend selection is configuration, not contract.

---

### 6.5 Policy Engine

#### 6.5.1 Responsibility

Evaluate governance rules against Tasks, Plans, and individual invocations. Produce a Decision that governs downstream behavior.

#### 6.5.2 Decision Model

```json
{
  "decision": "allow_with_constraints",
  "reason": "classification internal; rate OK",
  "constraints": { "max_latency_ms": 2000, "redact_fields": ["patient_name"] },
  "policy_version": "default@v3",
  "eval_time_ms": 4
}
```

decision ∈ {allow, deny, require_approval, allow_with_constraints}.

#### 6.5.3 Evaluation Hooks (Normative)

| Hook | Trigger | Effect on deny |
|---|---|---|
| admission | Before Router | Task rejected with 403 POLICY_DENIED |
| pre_dispatch | Before each subsystem call | Step rejected; Plan fails per on_failure policy |
| post_result | After subsystem returns | Result redacted, quarantined, or step marked failed |
| scheduled | Per cron / interval | Emits policy.alert or policy.drift events |

#### 6.5.4 Policy Input Document

Every evaluation receives:

```json
{
  "action": "task.admit",
  "task": { "...": "§8.2" },
  "plan": { "...": "§8.3 if post-routing" },
  "step": { "...": "if pre_dispatch or post_result" },
  "subsystem": { "id": "quenne-llm@1.4.0", "domain": "cloud", "governance": {} },
  "context": { "tenant": "acme", "client_ip": "10.0.0.5", "ts": "..." }
}
```

#### 6.5.5 Default Policy Bundle (Rego)

```rego
package quenne.policy

default allow := false

allow {
    input.action == "task.admit"
    input.task.constraints.data_classification != "restricted"
}

allow {
    input.action == "subsystem.invoke"
    input.task.constraints.data_classification != "restricted"
    not killswitch_active(input.subsystem.id)
}

require_approval {
    input.action == "subsystem.invoke"
    input.step.constraints.requires_human_approval == true
}

deny {
    input.action == "subsystem.invoke"
    input.task.constraints.data_classification == "restricted"
    input.subsystem.domain != "cloud"
}

deny {
    input.action == "task.admit"
    rate_limit_exceeded(input.context.tenant)
}

killswitch_active(id) {
    data.killswitch.scopes[_] == id
}
```

#### 6.5.6 Fail-Closed Semantics

| Condition | Behavior |
|---|---|
| Engine unreachable > policy_timeout_ms (default 200) | deny with reason POLICY_UNAVAILABLE; audit entry emitted |
| Bundle signature invalid | deny all requests; emit policy.bundle.invalid critical alert |
| Eval error | deny with reason POLICY_ERROR; audit entry includes error class |

Operators MAY grant a time-bounded bypass via POST /v1/policy/bypass (admin only, max 15 min, always audited with reason).

#### 6.5.7 Policy Bundles

· Bundles are compiled Rego, signed by an authorized key.
· Distribution: OPA bundle API or signed OCI artifact.
· Versioning: {bundle}@{semver}. Rollout is staged (5% → 25% → 100%) with automatic rollback on policy.alert rate regression.

---

### 6.6 Human-in-the-Loop (HITL) Gateway

#### 6.6.1 Responsibility

Mediate actions requiring human approval. Provide approval workflows with bounded TTL and full audit.

#### 6.6.2 Approval Request State Machine

```
    ┌──────────┐  create   ┌──────────┐
    │  —       │──────────▶│ PENDING  │
    └──────────┘           └────┬─────┘
                                │
              ┌─────────────────┼─────────────────┐
              │ approve         │ deny            │ expire
              ▼                 ▼                 ▼
         ┌──────────┐     ┌──────────┐      ┌──────────┐
         │ APPROVED │     │  DENIED  │      │ EXPIRED  │
         └──────────┘     └──────────┘      └──────────┘
```

#### 6.6.3 Request Schema

```json
{
  "request_id": "apr_01hx8z9c7e0ka3v5r2n7wq3bmw",
  "task_id": "tsk_01hx8z9c7e0ka3v5r2n7wq3bmt",
  "plan_id": "pln_01hx8z9c7e0ka3v5r2n7wq3bmu",
  "step_id": "s2",
  "action": "subsystem.invoke",
  "capability": "payment.execute",
  "reason": "policy:payment-v1 requires approval",
  "requested_by": "policy:default@v3",
  "approvers": ["role:finance-safety"],
  "expires_at": "2026-12-07T10:25:00.000Z",
  "status": "PENDING",
  "context": { "...": "redacted summary of the action" }
}
```

#### 6.6.4 Approval SLA

· Default TTL: 24 hours (configurable per policy: approval.ttl_s).
· On expiry: status → EXPIRED, task fails with 403 APPROVAL_TIMEOUT, audit entry emitted.
· Approver notification: WebSocket/SSE push, email, and webhook (configurable).

#### 6.6.5 Sensitive Action Requirements

Actions in the following capabilities MUST default to require_approval unless policy explicitly delegates:

· payment.*
· physical.motion.*
· medical.recommend.*
· orbital.maneuver.*
· security.disable.*

This list is normative; extensions require an ADR.

#### 6.6.6 Replay Protection

An apr_ token is single-use. The system MUST reject replays of an approved apr_ for a different step_id, payload_hash, or task_id.

---

### 6.7 Kill-Switch Controller

#### 6.7.1 Responsibility

Provide immediate, scoped containment of subsystem activity.

#### 6.7.2 Scopes

| Scope | Effect |
|---|---|
| global | All invocations denied |
| domain:{name} | All invocations to that domain denied |
| subsystem:{id} | All invocations to that subsystem denied |
| capability:{id} | All invocations of that capability denied |

#### 6.7.3 Engagement

```
POST /v1/killswitch/{scope}
{
  "reason": "detected anomalous payment pattern",
  "drain_mode": "abort" | "complete_current",
  "expires_at": "2026-12-06T12:00:00.000Z"   // optional; default = manual release
}
```

· Propagation: via State Bus; effective within 1s (INV-9).
· Active kill-switches are evaluated by the Policy Engine at admission and pre_dispatch.
· Every engagement/release is a critical audit entry.

#### 6.7.4 Drain Modes

· abort: active steps receive /cancel; tasks fail with 423 KILLSWITCH_ACTIVE.
· complete_current: active steps allowed to finish; new steps denied.

For CRITICAL priority tasks, default drain mode is complete_current (safety-of-completion principle).

---

### 6.8 Audit Ledger

#### 6.8.1 Responsibility

Provide an append-only, tamper-evident record of all decisions and actions.

#### 6.8.2 Entry Schema

```json
{
  "seq": 104822,
  "ts": "2026-12-06T10:25:01.221Z",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "tenant": "acme",
  "actor": "policy:default@v3",
  "action": "task.admit",
  "subject": { "task_id": "tsk_01hx...", "capability": "text.generate" },
  "decision": "require_approval",
  "reason": "requires_human_approval",
  "prev_hash": "sha256:9f2c...",
  "hash": "sha256:1a2b..."
}
```

#### 6.8.3 Hash Chain

hash = sha256(canonical_json(entry_without_hash)) where canonical_json uses sorted keys and no whitespace. prev_hash MUST equal the previous entry's hash. Verification runs on every append; a break triggers audit.chain.broken (critical).

#### 6.8.4 Anchoring

· Every 10,000 entries, the ledger writes an anchor record to a WORM store (S3 Object Lock, GCS retention, or on-chain per deployment policy).
· Anchor record includes {seq, hash, ts, previous_anchor_hash}.

#### 6.8.5 Retention

| Classification | Default retention |
|---|---|
| restricted | 400 days |
| confidential | 400 days |
| internal | 90 days |
| public | 90 days |

Retention is minimum; operators MAY extend. Deleting entries is prohibited; archival is by cold storage tier.

#### 6.8.6 Query API

· GET /v1/audit?trace_id=...
· GET /v1/audit?subsystem=...&since=...
· GET /v1/audit/verify?from_seq=...&to_seq=... → chain integrity report

All queries are authenticated and audited (audit.read).

---

### 6.9 Observability Plane

#### 6.9.1 Signals

· Traces — W3C trace context; every Task = root span.
· Metrics — Prometheus exposition on /metrics.
· Logs — structured JSON, correlated by trace_id.
· Audit — see §6.8.

#### 6.9.2 Span Naming Convention

```
quenne.task.submit
quenne.task.plan
quenne.policy.evaluate
quenne.scheduler.admit
quenne.subsystem.invoke        (one per step)
quenne.state.write
quenne.hitl.request
quenne.audit.append
```

#### 6.9.3 Metrics (Normative Names)

```
quenne_meta_tasks_total{status,capability,tenant}
quenne_meta_task_duration_ms_bucket{capability,quantile}
quenne_meta_plan_latency_ms_bucket{quantile}
quenne_meta_policy_decisions_total{decision,hook}
quenne_meta_policy_eval_ms_bucket{quantile}
quenne_meta_subsystem_health{subsystem,state}
quenne_meta_scheduler_queue_depth{domain,priority}
quenne_meta_scheduler_admissions_total{result,domain}
quenne_meta_hitl_requests_total{status}
quenne_meta_audit_entries_total
quenne_meta_audit_verify_failures_total
quenne_meta_killswitch_active{scope}
quenne_meta_state_bus_writes_total{backend}
```

#### 6.9.4 Sampling

· Head-based default: 10% of Tasks.
· priority_class >= HIGH: 100%.
· Error spans: 100% (tail-based override).
· Sampling decisions are logged per task.

#### 6.9.5 Logging

· Format: JSON with required fields ts, level, trace_id, span_id, component, msg.
· Sensitive payloads MUST be redacted unless data_classification == "public".
· Log volume SLO: ≤ 0.5 MB/s per control-plane replica at 5,000 tasks/s.

---

## 7. Subsystem Contract (Normative)

### 7.1 Conformance

A conforming subsystem MUST:

1. Publish a manifest valid against manifest-1.0.json (§8.1).
2. Expose, over mTLS, POST /rpc/{capability_id}, GET /health, GET /metrics, POST /cancel/{invocation_id}.
3. Propagate traceparent (W3C) inbound to outbound calls.
4. Echo trace_id in every InvokeResponse.
5. Enforce the data_classification_max ceiling declared in its manifest.
6. Be idempotent for invocation_id within a 15-minute window.
7. Not call other subsystems directly (INV-1 corollary).

A conforming subsystem SHOULD:

8. Emit its own OTel spans for internal work.
9. Expose a /.well-known/quenne-subsystem.json for documentation.
10. Support /cancel gracefully (return within cancel_grace_s, default 5s).

### 7.2 MUST NOT

· Subsystems MUST NOT bypass META to invoke other subsystems.
· Subsystems MUST NOT accept invocations without mTLS verification.
· Subsystems MUST NOT return InvokeResponse with a trace_id differing from the request.

### 7.3 Manifest Example (canonical)

```yaml
schema_version: "1.0"
name: quenne-llm
version: "1.4.0"
description: "QUENNE language model inference subsystem"
maintainers:
  - name: Nicolas E. Santiago
    contact: nick@quenne.dev
domain: cloud
capabilities:
  - id: text.generate
    version: "1.x"
    inputs:  [prompt, context]
    outputs: [text]
    qos: { p50_ms: 400, p99_ms: 2500, max_concurrency: 128 }
    cost_model: { unit: tokens, price_per_unit: 0.000002 }
  - id: text.reason
    version: "1.x"
    inputs:  [prompt]
    outputs: [plan]
    qos: { p99_ms: 3000 }
resources:
  compute: { type: gpu, count: 1, memory_gb: 40 }
  network: { egress_mbps: 500 }
  energy_class: medium
governance:
  data_classification_max: internal
  requires_human_approval: false
  approvers: [ai-safety-role]
interfaces:
  rpc:     https://quenne-llm.internal:443/rpc
  health:  https://quenne-llm.internal:443/health
  metrics: https://quenne-llm.internal:443/metrics
  auth:    spiffe://quenne/llm
```

---

## 8. Data Models

### 8.1 Manifest Schema (manifest-1.0.json)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://quenne.dev/schemas/manifest-1.0.json",
  "title": "QUENNE Subsystem Manifest v1.0",
  "type": "object",
  "required": ["schema_version", "name", "version", "domain", "capabilities", "interfaces"],
  "additionalProperties": false,
  "properties": {
    "schema_version": { "const": "1.0" },
    "name":           { "type": "string", "pattern": "^[a-z][a-z0-9-]{2,63}$" },
    "version":        { "type": "string", "pattern": "^\\d+\\.\\d+\\.\\d+$" },
    "description":    { "type": "string", "maxLength": 1024 },
    "maintainers":    {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["name"],
        "properties": { "name": {"type":"string"}, "contact": {"type":"string"} }
      }
    },
    "domain": { "enum": ["edge", "cloud", "orbital", "swarm"] },
    "capabilities": {
      "type": "array", "minItems": 1,
      "items": {
        "type": "object",
        "required": ["id", "version", "inputs", "outputs"],
        "additionalProperties": false,
        "properties": {
          "id":      { "type": "string", "pattern": "^[a-z][a-z0-9_.]{2,127}$" },
          "version": { "type": "string", "pattern": "^\\d+\\.(x|\\d+)$" },
          "inputs":  { "type": "array", "items": { "type": "string" } },
          "outputs": { "type": "array", "items": { "type": "string" } },
          "qos": {
            "type": "object",
            "properties": {
              "p50_ms": {"type":"number","minimum":0},
              "p99_ms": {"type":"number","minimum":0},
              "max_concurrency": {"type":"integer","minimum":1}
            }
          },
          "cost_model": {
            "type": "object",
            "properties": {
              "unit": {"type":"string"},
              "price_per_unit": {"type":"number","minimum":0}
            }
          }
        }
      }
    },
    "resources": {
      "type": "object",
      "properties": {
        "compute": {
          "type": "object",
          "properties": {
            "type": {"enum": ["cpu","gpu","tpu","fpga","photonic","quantum"]},
            "count": {"type":"integer","minimum":1},
            "memory_gb": {"type":"number","minimum":0}
          }
        },
        "network": { "type": "object", "properties": { "egress_mbps": {"type":"number"} } },
        "energy_class": { "enum": ["low","medium","high"] }
      }
    },
    "governance": {
      "type": "object",
      "properties": {
        "data_classification_max": { "enum": ["public","internal","confidential","restricted"] },
        "requires_human_approval": { "type": "boolean" },
        "approvers": { "type": "array", "items": { "type": "string" } }
      }
    },
    "interfaces": {
      "type": "object",
      "required": ["rpc", "health"],
      "additionalProperties": false,
      "properties": {
        "rpc":     { "type": "string", "format": "uri" },
        "health":  { "type": "string", "format": "uri" },
        "metrics": { "type": "string", "format": "uri" },
        "auth":    { "type": "string" }
      }
    }
  }
}
```

### 8.2 Task Request (task.json)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://quenne.dev/schemas/task.json",
  "type": "object",
  "required": ["capability", "payload"],
  "properties": {
    "capability":     { "type": "string" },
    "version":        { "type": "string" },
    "requires":       { "type": "array", "items": { "type": "string" } },
    "depends":        { "type": "array", "items": { "type": "string" } },
    "payload":        { "type": "object" },
    "constraints": {
      "type": "object",
      "properties": {
        "max_latency_ms": {"type":"integer","minimum":1},
        "data_classification": {"enum": ["public","internal","confidential","restricted"]},
        "requires_human_approval": {"type":"boolean"},
        "priority_class": {"enum": ["CRITICAL","HIGH","NORMAL","LOW","PREEMPTIBLE"]},
        "preferred_subsystem": {"type":"string"}
      }
    },
    "decomposition":  { "enum": ["none","auto"] },
    "idempotency_key":{ "type": "string" },
    "tenant":         { "type": "string" }
  }
}
```

### 8.3 Plan (plan.json)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://quenne.dev/schemas/plan.json",
  "type": "object",
  "required": ["plan_id","task_id","trace_id","steps","plan_hash"],
  "properties": {
    "plan_id":  { "type": "string" },
    "task_id":  { "type": "string" },
    "trace_id": { "type": "string", "pattern": "^[0-9a-f]{32}$" },
    "plan_hash":{ "type": "string", "pattern": "^sha256:[0-9a-f]{64}$" },
    "steps": {
      "type": "array", "minItems": 1,
      "items": {
        "type": "object",
        "required": ["step_id","capability","subsystem"],
        "properties": {
          "step_id":     { "type": "string" },
          "capability":  { "type": "string" },
          "subsystem":   { "type": "string" },
          "depends_on":  { "type": "array", "items": { "type": "string" } },
          "constraints": { "type": "object" },
          "policy_hooks":{ "type": "array", "items": { "type": "string" } }
        }
      }
    }
  }
}
```

### 8.4 InvokeRequest / InvokeResponse

```json
// InvokeRequest
{
  "invocation_id": "inv_01hx8z9c7e0ka3v5r2n7wq3bmv",
  "task_id": "tsk_01hx8z9c7e0ka3v5r2n7wq3bmt",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "capability": "text.generate",
  "payload": { "prompt": "..." },
  "constraints": { "max_latency_ms": 2000, "data_classification": "internal" },
  "idempotency_key": "sha256:1a2b...",
  "deadline_ms": 2000
}

// InvokeResponse
{
  "invocation_id": "inv_01hx8z9c7e0ka3v5r2n7wq3bmv",
  "status": "OK",
  "output": { "text": "..." },
  "usage": { "tokens": 812 },
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "error": null
}
```

status ∈ {OK, ERROR, CANCELLED, TIMEOUT, DENIED}.

### 8.5 AuditEntry

See §6.8.2; JSON Schema audit-entry.json requires all fields shown.

### 8.6 ApprovalRequest

See §6.6.3; JSON Schema approval-request.json.

---

## 9. Wire Protocol

### 9.1 Transport Matrix

| Client | Protocol | Auth |
|---|---|---|
| External apps | HTTPS (REST) | OIDC bearer |
| Internal services | gRPC over mTLS | SPIFFE |
| Subsystems | HTTPS mTLS (RPC) | SPIFFE |
| Admin CLI | HTTPS | OIDC + step-up MFA for destructive ops |

### 9.2 Common Headers

| Header | Required | Notes |
|---|---|---|
| Authorization: Bearer \<jwt\> | Yes (REST) | OIDC |
| traceparent | Yes | W3C |
| tracestate | Optional | W3C |
| Idempotency-Key | Optional | For POST /v1/tasks |
| X-Quenne-Tenant | Yes | Tenant identifier |
| X-Quenne-Client | Optional | Client name for audit |

### 9.3 REST API (v1)

| Method | Path | Purpose |
|---|---|---|
| POST | /v1/tasks | Submit task |
| GET | /v1/tasks/{id} | Status / result |
| POST | /v1/tasks/{id}/cancel | Cancel |
| GET | /v1/plans/{id} | Retrieve plan |
| POST | /v1/registry/subsystems | Register |
| DELETE | /v1/registry/subsystems/{id} | Deregister |
| GET | /v1/registry/subsystems | List |
| GET | /v1/registry/capabilities | List capabilities |
| POST | /v1/approvals/{id}/decide | Approve/deny |
| GET | /v1/approvals | List pending |
| POST | /v1/killswitch/{scope} | Engage |
| DELETE | /v1/killswitch/{scope} | Release |
| GET | /v1/audit | Query ledger |
| GET | /v1/audit/verify | Verify chain |
| POST | /v1/policy/bypass | Time-bounded bypass |
| GET | /v1/healthz | Liveness |
| GET | /v1/readyz | Readiness |
| GET | /v1/version | Build metadata |

### 9.4 Task Submission (canonical example)

```http
POST /v1/tasks HTTP/1.1
Host: meta.quenne.internal
Authorization: Bearer eyJ...
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
X-Quenne-Tenant: acme
Idempotency-Key: sha256:9f2c...
Content-Type: application/json

{
  "capability": "text.reason",
  "version": "1.x",
  "payload": { "prompt": "Draft a triage plan for anomaly event A-77." },
  "constraints": {
    "max_latency_ms": 3000,
    "data_classification": "internal",
    "priority_class": "HIGH"
  },
  "decomposition": "none"
}
```

```http
HTTP/1.1 202 Accepted
Content-Type: application/json

{
  "task_id": "tsk_01hx8z9c7e0ka3v5r2n7wq3bmt",
  "plan_id": "pln_01hx8z9c7e0ka3v5r2n7wq3bmu",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "status": "RUNNING",
  "links": {
    "self": "/v1/tasks/tsk_01hx8z9c7e0ka3v5r2n7wq3bmt",
    "trace": "https://otel.quenne.internal/trace/4bf92f3577b34da6a3ce929d0e0e4736"
  }
}
```

### 9.5 Error Envelope

```json
{
  "error": {
    "code": "POLICY_DENIED",
    "message": "data_classification restricted not permitted for subsystem domain edge",
    "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
    "details": { "hook": "admission", "policy_version": "default@v3" }
  }
}
```

### 9.6 Object Handoff (large payloads)

For payloads > 256 KiB:

1. Client uploads payload via POST /v1/objects → object_id.
2. Client submits task with payload: {"$ref": "obj_..."}.
3. META passes object_id to the subsystem in InvokeRequest.
4. Subsystem fetches payload directly from object store using a scoped pre-signed URL provided by META.
5. Object is garbage-collected after max(plan_deadline, 24h).

Pre-signed URLs MUST be scoped to a single subsystem identity and expire within 15 minutes.

### 9.7 gRPC API (protobuf)

```protobuf
syntax = "proto3";
package quenne.meta.v1;

service Meta {
  rpc SubmitTask(SubmitTaskRequest) returns (SubmitTaskResponse);
  rpc GetTask(GetTaskRequest) returns (TaskStatus);
  rpc CancelTask(CancelTaskRequest) returns (CancelTaskResponse);
  rpc RegisterSubsystem(RegisterSubsystemRequest) returns (RegisterSubsystemResponse);
  rpc DecideApproval(DecideApprovalRequest) returns (DecideApprovalResponse);
  rpc EngageKillSwitch(EngageKillSwitchRequest) returns (KillSwitchResponse);
}

service Subsystem {
  rpc Invoke(InvokeRequest) returns (InvokeResponse);
  rpc Health(HealthRequest) returns (HealthResponse);
  rpc Cancel(CancelRequest) returns (CancelResponse);
}

message InvokeRequest {
  string invocation_id = 1;
  string task_id = 2;
  string trace_id = 3;
  string capability = 4;
  bytes  payload = 5;       // JSON
  map<string,string> constraints = 6;
  string idempotency_key = 7;
  int32  deadline_ms = 8;
}

message InvokeResponse {
  string invocation_id = 1;
  enum Status { OK = 0; ERROR = 1; CANCELLED = 2; TIMEOUT = 3; DENIED = 4; }
  Status status = 2;
  bytes  output = 3;        // JSON
  map<string,string> usage = 4;
  string trace_id = 5;
  string error = 6;
}
```

Full .proto files are maintained in rpc/quenne_meta.proto and rpc/quenne_subsystem.proto.

---

## 10. Algorithms (Formal)

### 10.1 Deterministic Plan (pseudo-code)

```python
def plan(task, registry_snapshot, policy_decision, weights=DEFAULT_WEIGHTS):
    assert policy_decision.decision in {"allow", "allow_with_constraints"}

    if task.requires:
        return build_decomposition_dag(task, registry_snapshot, weights)

    candidates = registry_snapshot.find_capability(task.capability, task.version)
    if not candidates:
        raise NoCapabilityError(task.capability)

    eligible = [c for c in candidates
                if policy_eligible(task, c, policy_decision)]
    if not eligible:
        raise PolicyIneligibleError(task.capability)

    ranked = sorted(
        eligible,
        key=lambda c: (-score(c, task, weights), c.subsystem_id),
    )
    best = ranked[0]
    return Plan(
        plan_id=ulid(prefix="pln_"),
        task_id=task.task_id,
        trace_id=task.trace_id,
        steps=[PlanStep(step_id="s1", capability=task.capability,
                        subsystem=best.subsystem_id,
                        constraints=task.constraints,
                        policy_hooks=["pre_dispatch"])],
        plan_hash=sha256(canonicalize(steps)),
    )
```

### 10.2 Determinism Verification

· plan_hash is computed over canonical JSON of steps only (excluding volatile fields).
· Two calls with identical (task, registry_snapshot, policy_decision) MUST produce identical plan_hash.
· Golden tests in tests/test_determinism.py enforce this across 100 randomized inputs.

### 10.3 Scheduler Admission (formal)

See §6.3.4. Reservation tokens are UUIDv4; release is idempotent.

### 10.4 Circuit Breaker (per subsystem)

```
CLOSED: pass through; on success reset failure_count.
         on 5 consecutive failures → OPEN.
OPEN:   reject immediately with SUBSYSTEM_UNAVAILABLE; after 30s → HALF_OPEN.
HALF_OPEN: allow 1 probe; success → CLOSED; failure → OPEN.
```

### 10.5 Retry Policy (per step)

· Max attempts: 2 (i.e., 1 retry).
· Idempotency required (invocation_id stable across retries).
· Retry only on TIMEOUT and SUBSYSTEM_ERROR, never on DENIED.
· Backoff: 200ms, 800ms.

### 10.6 Compensation on Partial Failure

Per step on_failure policy (declared in Plan):

· abort: cancel remaining steps; return failure.
· rollback: invoke compensating capabilities if declared (capability.compensate_by).
· continue: proceed with partial result; requires explicit allow_with_constraints from policy.

---

## 11. Security & Threat Model

### 11.1 Identity

· Workloads (subsystems, META components): SPIFFE identities in a dedicated trust domain spiffe://quenne/. mTLS with short-lived X.509 SVIDs (≤1h).
· Clients: OIDC-issued JWTs, audience-bound to quenne-meta, max token lifetime 1h.
· Humans (approvers): OIDC + step-up MFA for approval decisions on CRITICAL actions.

### 11.2 Authorization (RBAC)

| Role | Permissions |
|---|---|
| viewer | Read task/plan/audit (own tenant) |
| operator | viewer + register/deregister + read health |
| approver | viewer + decide approvals assigned to them |
| admin | operator + kill-switch + policy bypass + force register |
| subsystem | invoke only; scope limited to own SPIFFE ID |

### 11.3 Transport

· TLS 1.3 only; cipher suites per FIPS/BCP 195.
· Mutual authentication on all internal paths.
· Certificate revocation via OCSP/CRL; short-lived SVIDs reduce reliance.

### 11.4 Data Classification & Handling

| Level | At rest | In transit | Cross-domain |
|---|---|---|---|
| public | no encryption required (recommended) | TLS | allowed |
| internal | encrypted | mTLS | allowed |
| confidential | encrypted + KMS-managed keys | mTLS + payload encryption | policy-gated |
| restricted | encrypted + HSM | mTLS + payload encryption + per-call approval | cloud only unless policy allows |

### 11.5 Threat Model (STRIDE Summary)

| Threat | Vector | Mitigation |
|---|---|---|
| Spoofing | Rogue subsystem joins registry | SPIFFE identity + manifest signature verification |
| Tampering | Audit log modification | Merkle chain + external anchor |
| Repudiation | Client denies task | Signed JWT + audit entry with client identity |
| Information disclosure | Payload leak between tenants | Namespace + classification enforcement + encryption |
| DoS | Flood of tasks | Rate limits + priority scheduling + backpressure |
| Elevation of privilege | Scope creep via approval replay | Single-use approval tokens bound to payload_hash |
| Supply chain | Malicious manifest/bundle | Signed manifests (Sigstore); signed policy bundles |
| Confused deputy | Subsystem invoked on behalf of wrong tenant | tenant propagated and checked at every hop |
| Replay | Reuse of invocation_id | Idempotency key + single-use approvals |
| Model exfiltration | Adversarial prompts extracting weights | Subsystem-level (out of META scope); META enforces rate and data-classification |
| Orbital link hijack | Man-in-the-middle on uplink | mTLS + payload encryption + manifest pinning |

### 11.6 Secrets

· No secrets in manifests, environment variables, or logs.
· Secrets loaded from Vault/KMS at process start; rotated ≤90 days.
· Subsystem credentials: SPIFFE SVIDs, auto-rotated ≤1h.

### 11.7 Supply Chain

· Reproducible builds; signed releases (Sigstore/cosign).
· SBOM (CycloneDX) published per release.
· Dependency scanning in CI (pip-audit, osv-scanner).

---

## 12. Reliability & Failure Semantics

### 12.1 Failure Matrix

| Component failure | Behavior | Recovery |
|---|---|---|
| Registry unavailable | Router uses cached snapshot ≤60s; beyond → 503 REGISTRY_STALE | Auto-retry with backoff; alert after 120s |
| Policy Engine unavailable | Fail-closed: deny unless valid bypass | Auto-retry; alert after 30s |
| State Bus unavailable | State-dependent tasks denied; stateless continue | Auto-reconnect |
| Scheduler unavailable | Tasks queue at API (202 + status: QUEUED) | Auto-restart |
| HITL Gateway unavailable | require_approval tasks queue; others continue | Out-of-band approver notification |
| Kill-Switch Controller unavailable | Fail-safe: treat all scopes as engaged? No — see ADR-0005; last-known state with 1s staleness; alert critical | Manual API override |
| Audit Ledger unavailable | Fail-closed: all tasks denied until ledger writable | Auto-retry; page on ≥5s outage |
| Subsystem timeout | Step fails; retry per §10.5; circuit breaker opens on repeated failure | Half-open probe at 30s |
| Partial plan failure | Per-step on_failure policy | Compensation (§10.6) |

Audit unavailability is fail-closed because INV-2/INV-3 cannot be satisfied without the ledger. This is a deliberate trade-off.

### 12.2 SLOs

| SLI | SLO | Measurement window |
|---|---|---|
| API availability | 99.95% | 30 days |
| Task success (excluding subsystem errors) | 99.9% | 30 days |
| Policy eval p99 | ≤10 ms | 5 minutes |
| Router planning p99 | ≤20 ms | 5 minutes |
| Control-plane overhead p99 | ≤50 ms | 5 minutes |
| Audit write p99 | ≤15 ms | 5 minutes |
| Kill-switch propagation | ≤1 s | per event |

### 12.3 Disaster Recovery

| Scenario | RTO | RPO |
|---|---|---|
| Single AZ loss | 60 s | 0 (multi-AZ state backend) |
| Region loss | 15 min | ≤2 s (registry), ≤5 s (audit) |
| Ledger corruption | 4 h | last anchor |
| Policy bundle compromise | 30 s | n/a (rollback to previous signed bundle) |

---

## 13. Performance & Scalability

### 13.1 Latency Budget (control plane, p99)

| Operation | Budget |
|---|---|
| Auth + routing | 10 ms |
| Registry lookup | 2 ms |
| Policy admission | 10 ms |
| Scheduler admission | 5 ms |
| Plan construction | 3 ms |
| Audit append | 15 ms |
| Response assembly | 5 ms |
| **Total** | **50 ms** |

### 13.2 Throughput Targets

| Component | Target | Method |
|---|---|---|
| API (per replica) | ≥1,000 tasks/s | Horizontal scale |
| Router (per replica) | ≥5,000 plans/s | In-memory snapshot |
| Policy (per replica) | ≥10,000 evals/s | Local OPA |
| Audit (per shard) | ≥20,000 appends/s | Batch write |
| State Bus (per region) | ≥50,000 KV ops/s | Redis cluster |

### 13.3 Load Test Methodology

· Tools: k6 (REST), ghz (gRPC).
· Baseline: 1× target for 1h.
· Stress: 5× target for 30m.
· Spike: 0 → 10× in 30s; verify no deadlock and recovery.
· Chaos during load: kill 1 replica of each component; verify SLOs hold within 60s.

### 13.4 Resource Footprint (per replica, steady state at 1×)

| Component | CPU | Memory |
|---|---|---|
| API | 2 vCPU | 1 GiB |
| Router | 2 vCPU | 2 GiB (registry snapshot) |
| Scheduler | 1 vCPU | 512 MiB |
| Policy (OPA sidecar) | 2 vCPU | 1 GiB |
| Audit (per shard) | 2 vCPU | 2 GiB |
| HITL | 1 vCPU | 512 MiB |
| Observability | 1 vCPU | 512 MiB |

---

## 14. Deployment & Operations

### 14.1 Topologies

#### 14.1.1 Single-Region (dev/small)

```yaml
# docker-compose.yml (excerpt)
services:
  api:      { image: quenne/meta-api:1.0.0, ports: ["8080:8080"] }
  router:   { image: quenne/meta-router:1.0.0 }
  scheduler:{ image: quenne/meta-scheduler:1.0.0 }
  policy:   { image: openpolicyagent/opa:0.66.0, command: "run --server" }
  statebus: { image: redis:7-alpine }
  audit:    { image: quenne/meta-audit:1.0.0 }
  otel:     { image: otel/opentelemetry-collector:0.108.0 }
```

#### 14.1.2 Multi-Region (production)

· Router/Scheduler/Policy: regional (independent cohorts).
· Registry: globally replicated, ≤2s convergence (event-log based).
· Audit: sharded by tenant, with cross-region anchors.
· State Bus: regional, with cross-region replication for confidential+ namespaces only.
· Kill-switch state: globally replicated, RPO 0 (synchronous for engagement).

#### 14.1.3 Edge/Orbital Proxy

· Lightweight META proxy (single binary, ≤50 MiB).
· Local registry cache (max staleness configurable; default 5 min for orbital).
· Local policy subset (compiled bundle pinned to last known good).
· Store-and-forward audit buffer (bounded; oldest dropped with audit.dropped counter).
· Policy: if local cache is stale beyond max_staleness, proxy MUST deny all non-public tasks (fail-closed).

### 14.2 Kubernetes Deployment (excerpt)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: quenne-meta-api
spec:
  replicas: 3
  selector: { matchLabels: { app: quenne-meta-api } }
  template:
    metadata:
      labels: { app: quenne-meta-api }
    spec:
      containers:
        - name: api
          image: quenne/meta-api:1.0.0
          ports: [{ containerPort: 8080 }]
          livenessProbe:  { httpGet: { path: /v1/healthz, port: 8080 } }
          readinessProbe: { httpGet: { path: /v1/readyz,  port: 8080 } }
          resources:
            requests: { cpu: "1", memory: "512Mi" }
            limits:   { cpu: "2", memory: "1Gi" }
```

Full manifests (Deployment, Service, HPA, PDB, NetworkPolicy, ServiceAccount, RBAC) are maintained in deploy/k8s/.

### 14.3 Configuration Reference

| Key | Type | Default | Notes |
|---|---|---|---|
| orchestrator.bind | string | 0.0.0.0:8080 | API listener |
| orchestrator.grpc_bind | string | 0.0.0.0:9090 | gRPC listener |
| registry.health_interval_s | int | 15 | Health poll |
| registry.cache_staleness_s | int | 60 | Max snapshot age |
| policy.backend | string | opa | opa \| embedded |
| policy.timeout_ms | int | 200 | Fail-closed timeout |
| policy.bundle_source | string | oci://… | Signed bundle |
| scheduler.max_queue | int | 100000 | Backpressure |
| state_bus.backend | string | redis | memory \| redis \| nats \| etcd |
| state_bus.url | string | — | |
| hitl.default_ttl_s | int | 86400 | |
| audit.anchor_interval | int | 10000 | Entries per anchor |
| audit.retention_days | int | 90 / 400 | per classification |
| telemetry.exporter | string | otlp | otlp \| console |
| telemetry.sampling_ratio | float | 0.1 | Head sampling |

### 14.4 Observability Runbook References

· docs/runbooks/api-5xx.md
· docs/runbooks/policy-unavailable.md
· docs/runbooks/audit-chain-broken.md
· docs/runbooks/killswitch-drain.md

### 14.5 Backup & Restore

· Registry: event log backup; restore replays events (≤5 min to rehydrate 10k subsystems).
· Audit: cold-tier replication + anchor verification on restore.
· Policy bundles: version-controlled in git; restore by pinning bundle version.

---

## 15. Versioning & Compatibility

### 15.1 Versioning Schemes

| Artifact | Scheme | Compatibility |
|---|---|---|
| META (this spec) | SemVer | /v1/, /v2/ for breaking |
| Manifest schema | MAJOR.MINOR | Accept same MAJOR |
| Capability version | MAJOR.x or MAJOR.MINOR | Router selects highest compatible |
| Policy bundle | SemVer | Independent of META |
| gRPC service | quenne.meta.v1 | v2 in new package |

### 15.2 Compatibility Matrix

| META version | Manifest 1.0 | Manifest 1.x | Subsystem Contract v1 |
|---|---|---|---|
| 1.0.x | ✅ | ✅ (fields ignored) | ✅ |
| 1.1.x | ✅ | ✅ (fields honored) | ✅ |
| 2.0.x | ✅ | ✅ | ✅ + optional v2 features |

### 15.3 Deprecation Policy

· Deprecations announced via Sunset header and changelog ≥90 days in advance.
· Removal requires a MAJOR bump.
· Deprecated fields are logged as deprecation.warning metrics.

### 15.4 Rollback

· Every release is deployable in ≤5 min rollback (blue/green).
· Policy bundle rollback is automatic on error-rate regression (>1% absolute increase over 5 min).

---

## 16. Testing & Conformance

### 16.1 Test Layers

| Layer | Scope | Tooling |
|---|---|---|
| Unit | Router scoring, scheduler admission, policy eval, schemas | pytest |
| Integration | Full task flow across mocks; HITL round-trip; kill-switch | pytest + testcontainers |
| Contract | Subsystem conformance (§16.4) | quenne-meta conformance CLI |
| Determinism | Same input → same plan_hash (100 vectors) | pytest |
| Chaos | Component kill during load; verify SLOs | k6 + Litmus |
| Performance | 1×, 5×, 10× targets | k6, ghz |
| Security | mTLS failure, token escalation, secret scan | trivy, osv-scanner, bandit |
| End-to-end | Cross-domain LLM → HITL → swarm → audit | pytest + compose |

### 16.2 Golden Tests

· 50 frozen (task, registry_snapshot, policy_decision) triples with expected plan_hash.
· CI fails on any drift.
· New golden vectors added with each PR that touches Router.

### 16.3 Chaos Scenarios (normative)

| Scenario | Expected |
|---|---|
| Kill Policy Engine | Requests denied within 30s; alert fires |
| Kill Audit shard | Tasks denied; alert critical |
| Partition State Bus | State-dependent tasks denied; stateless continue |
| Registry 60s outage | Router uses cache; no user-visible failure |
| Kill one Router replica during 5× load | p99 stays within SLO within 60s |

### 16.4 Subsystem Conformance Suite

The quenne-meta conformance CLI validates a candidate subsystem against §7:

```bash
quenne-meta conformance \
  --manifest ./subsystem.manifest.yaml \
  --endpoint https://quenne-llm.internal:443
```

Checks performed:

· Manifest schema validation
· mTLS handshake with expected SPIFFE ID
· /health returns 200 with valid JSON
· /metrics exposed and parseable
· /rpc/{capability} round-trip with test payload
· traceparent propagation verified
· trace_id echo verified
· Idempotency behavior (same invocation_id twice → same response)
· /cancel honored within cancel_grace_s
· Classification ceiling enforced (attempt restricted payload; expect DENIED)

Output: a signed conformance report suitable for registry admission (optional strict mode).

### 16.5 Acceptance Criteria for v1.0

· All chaos scenarios pass.
· Conformance suite passes against ≥3 reference subsystems.
· Determinism golden tests pass on ≥2 architectures.
· Security scan: 0 critical, 0 high findings.
· p99 SLOs met at 5× target load for 30 minutes.

---

## 17. Compliance & Governance Mapping

| Requirement source | META mechanism |
|---|---|
| ISO/IEC 27001 — Access control | RBAC + SPIFFE + OIDC (§11) |
| ISO/IEC 27001 — Logging | Audit Ledger + Observability (§6.8, §6.9) |
| ISO/IEC 42001 — AI risk management | HITL + Policy Engine (§6.5, §6.6) |
| NIST AI RMF 1.0 — Govern / Map / Measure / Manage | Policy hooks + audit + SLOs (§6.5, §6.8, §12.2) |
| GDPR Art. 5 — Data minimization | Classification ceilings + redaction (§11.4) |
| GDPR Art. 30 — Processing records | Audit Ledger (§6.8) |
| HIPAA §164.312(b) — Audit controls | Audit Ledger + anchors (§6.8) |
| SOC 2 CC7 — Monitoring | Observability + SLOs (§6.9, §12.2) |
| EU AI Act (high-risk) — Human oversight | HITL default for sensitive capabilities (§6.6.5) |

Audit export formats: JSON Lines, Parquet, and a signed provenance document compatible with W3C PROV.

---

## 18. Migration Guide for Subsystem Authors

### 18.1 Becoming META-Addressable (checklist)

1. Write a manifest (§7.3) and validate: quenne-meta validate --manifest ./subsystem.manifest.yaml.
2. Expose mTLS endpoints at /rpc/{capability}, /health, /metrics, /cancel/{id}.
3. Propagate traceparent inbound to all outbound calls.
4. Echo trace_id in InvokeResponse.
5. Enforce classification ceiling: reject payloads exceeding data_classification_max.
6. Implement idempotency for invocation_id (15-minute window).
7. Run conformance: quenne-meta conformance --manifest … --endpoint ….
8. Register: POST /v1/registry/subsystems.
9. Monitor: verify spans and metrics appear in observability plane.

### 18.2 Reference Implementations

· Python SDK: pip install quenne-subsystem
· TypeScript SDK: npm install @quenne/subsystem
· Example subsystems: examples/quenne-echo, examples/quenne-llm-stub

### 18.3 Common Pitfalls

· Not propagating trace context → orphaned spans; conformance fails.
· Returning different trace_id → audit correlation breaks; conformance fails.
· Ignoring classification ceiling → security incident; conformance fails.
· Non-idempotent writes without idempotency key → duplicate side effects on retry.

---

## 19. Open Questions & ADRs

Decisions made in this version are recorded in docs/adr/. The following remain open and are tracked:

| ADR | Question | Status |
|---|---|---|
| ADR-0001 | Cross-region strong consistency for restricted state? | Accepted: No. Regional isolation is mandatory; cross-region replication only for confidential and below. |
| ADR-0002 | LLM-based task decomposition? | Accepted (deferred): Rule-based only in v1.0; LLM-planner opt-in in v1.1 with determinism attestation. |
| ADR-0003 | Audit anchoring: WORM vs on-chain? | Accepted: WORM (S3 Object Lock / GCS retention) as default; on-chain optional. |
| ADR-0004 | Orbital manifest staleness limit? | Accepted: 5 min default; beyond → deny non-public tasks. |
| ADR-0005 | Kill-switch controller unavailability behavior? | Accepted: Use last-known state; alert critical; manual override API. Fail-open on this component (unlike policy) because automatic global kill would be catastrophic. |
| ADR-0006 | Audit Ledger unavailable → fail-closed? | Accepted: Yes. Fail-closed. |
| ADR-0007 | Default drain mode for CRITICAL tasks? | Accepted: complete_current. |

---

## 20. Appendices

### Appendix A — Error Code Registry

| Code | HTTP | gRPC | Meaning |
|---|---|---|---|
| NO_CAPABILITY | 404 | NOT_FOUND | No subsystem provides capability |
| POLICY_DENIED | 403 | PERMISSION_DENIED | Policy denied action |
| POLICY_INELIGIBLE | 403 | PERMISSION_DENIED | No candidate eligible under policy |
| POLICY_UNAVAILABLE | 503 | UNAVAILABLE | Fail-closed path triggered |
| POLICY_ERROR | 503 | INTERNAL | Eval error (fail-closed) |
| APPROVAL_REQUIRED | 202 | — | Task suspended awaiting approval |
| APPROVAL_TIMEOUT | 403 | DEADLINE_EXCEEDED | Approval expired |
| APPROVAL_REPLAY | 409 | FAILED_PRECONDITION | Approval token reused |
| RESOURCE_EXHAUSTED | 429 | RESOURCE_EXHAUSTED | Scheduler admission denied |
| SUBSYSTEM_UNAVAILABLE | 502 | UNAVAILABLE | Subsystem unhealthy/unreachable |
| SUBSYSTEM_ERROR | 502 | INTERNAL | Subsystem returned ERROR |
| TIMEOUT | 504 | DEADLINE_EXCEEDED | Step exceeded constraint |
| IDEMPOTENCY_CONFLICT | 409 | ALREADY_EXISTS | Same key, different payload |
| KILLSWITCH_ACTIVE | 423 | ABORTED | Scope blocked by kill-switch |
| SCHEMA_INVALID | 400 | INVALID_ARGUMENT | Schema violation |
| REGISTRY_STALE | 503 | UNAVAILABLE | Snapshot exceeds staleness |
| VERSION_CONFLICT | 409 | ALREADY_EXISTS | Manifest major collision |
| AUDIT_UNAVAILABLE | 503 | UNAVAILABLE | Fail-closed |
| UNAUTHORIZED | 401 | UNAUTHENTICATED | Missing/invalid token |
| FORBIDDEN | 403 | PERMISSION_DENIED | RBAC failure |
| NOT_FOUND | 404 | NOT_FOUND | Resource not found |
| RATE_LIMITED | 429 | RESOURCE_EXHAUSTED | Rate limit exceeded |
| INTERNAL | 500 | INTERNAL | Unexpected error |

### Appendix B — Audit Action Registry

task.admit, task.deny, task.complete, task.fail, plan.created, plan.completed, plan.failed, policy.decision, policy.bypass.granted, policy.bundle.loaded, policy.bundle.invalid, approval.requested, approval.decided, approval.expired, killswitch.engaged, killswitch.released, registry.register, registry.deregister, registry.health.change, subsystem.invoke, subsystem.result, subsystem.timeout, state.write, state.read_sensitive, audit.read, audit.verify.

### Appendix C — Example End-to-End Trace

Task: text.reason on quenne-llm@1.4.0, HIGH priority, internal classification.

```
trace_id=4bf92f3577b34da6a3ce929d0e0e4736
├── quenne.task.submit          (2 ms)
├── quenne.policy.evaluate       (4 ms)  decision=allow
├── quenne.task.plan             (3 ms)  plan_hash=sha256:1a2b...
├── quenne.scheduler.admit       (2 ms)  admitted
├── quenne.audit.append          (9 ms)  task.admit
├── quenne.subsystem.invoke      (412 ms) subsystem=quenne-llm@1.4.0
│   ├── (subsystem internal spans)
│   └── quenne.policy.evaluate   (3 ms)  post_result=allow
├── quenne.audit.append          (8 ms)  subsystem.result
└── quenne.task.complete         (1 ms)
Total: ~441 ms (control-plane overhead: ~29 ms)
```

### Appendix D — Glossary

See §3.1.

### Appendix E — Changelog

· 1.0.0-rc (2026-12-06): Complete normative spec. All components resolved. ADR-0001..0007 accepted.
· 0.1.0-draft (2026-12-05): Initial draft.

---

*End of QM-TS-001 v1.0.0*
