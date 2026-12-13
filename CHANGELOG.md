# Changelog

All notable changes to QUENNE-META are recorded here. Versions are the
repository's release tags; the documents inside carry their own versions
(QM-TS-001 is v1.0.0) and are noted as such.

## [0.1.0] — 2026-12-13

The first tagged release of QUENNE-META: the complete written design, the
working v0.1 skeleton (Capability Registry + Task Router), the contracts
every subsystem is built against, the conformance suite that proves the
contract, a production deployment bundle, and the operations runbooks the
spec calls for. Everything below was filed in this repository on
2026-12-05 / 2026-12-06, except the release pack noted at the end.

### Design documents

- **QUENNE-META Whitepaper v1.0** (`docs/QUENNE-META-WHITEPAPER.md`) —
  motivation, design principles, architecture, security and governance
  model, and the release roadmap.
- **QM-TS-001 v1.0.0** (`docs/QM-TS-001.md`) — the complete normative
  technical specification: components (§6), Subsystem Contract (§7), data
  models (§8), wire protocol (§9), failure matrix and SLOs (§12), and the
  error-code and audit-action registries (Appendices A–B). Its own
  changelog (Appendix E) records 0.1.0-draft (2026-12-05) and 1.0.0-rc
  (2026-12-06).
- **Architecture Decision Records** (`docs/adr/`) — ADR-0001 restricted
  state consistency, ADR-0003 audit anchoring (WORM default), ADR-0004
  orbital staleness, ADR-0005 kill-switch unavailability, ADR-0006 audit
  fail-closed, ADR-0007 CRITICAL drain mode — all Accepted; ADR-0002
  (LLM-based decomposition) Deferred to v1.1.

### Working code — the v0.1 skeleton

- **Capability Registry** (`quenne_meta/registry.py`) — loads subsystem
  manifests from files and resolves capabilities by id and version.
- **Task Router** (`quenne_meta/router.py`) — produces a deterministic,
  schema-shaped Plan for a task (INV-8), with a content `plan_hash`.
- **CLI** (`quenne_meta/cli.py`) — `quenne-meta plan` (dry-run a plan
  against a manifest set) and `quenne-meta conformance` (validate a
  subsystem against the Subsystem Contract, §16.4). `quenne-meta serve`
  is a stub in v0.1 and says so: *"serve: not implemented in v0.1"*.

### Contracts

- **JSON Schemas** (`schemas/`) — manifest-1.0, task, plan,
  invoke-request, invoke-response, audit-entry, approval-request,
  normative per QM-TS-001 §8.
- **gRPC protobuf contracts** (`rpc/`) — `quenne_common.proto`,
  `quenne_meta.proto` (MetaService, the control plane), and
  `quenne_subsystem.proto` (SubsystemService, which every subsystem must
  implement), with buf tooling configuration.

### Conformance & tests

- **Subsystem Conformance Suite** (`tests/conformance/`) — a runnable
  implementation of §16.4 with 9 checks (manifest schema, health,
  metrics, RPC round-trip, trace propagation, trace echo, idempotency,
  cancel, classification ceiling) and a reference mock subsystem.
- **quenne-llm stub example** (`examples/quenne-llm-stub/`) — a real HTTP
  subsystem implementing the full Subsystem Contract, passing the
  conformance suite over live HTTP. It is honestly labelled a stub: its
  replies are deterministic templates, not a language model.
- **Unit tests** (`tests/`) — schema validation, router behaviour, and
  protobuf compilation.
- Example manifest: `manifests/example-quenne-llm.yaml`.

### Deployment

- **Kubernetes bundle** (`deploy/k8s/`) — production manifests for all
  eight workloads (api, router, scheduler, policy, statebus, audit,
  hitl, otel-collector) with NetworkPolicies (default-deny plus one per
  workload), HPA, PodDisruptionBudgets, RBAC, and a kustomization entry
  point, per QM-TS-001 §14.

### Release pack (added with this tag)

- **Operations runbooks** (`docs/runbooks/`) — the four runbooks named in
  QM-TS-001 §14.4: `api-5xx.md`, `policy-unavailable.md`,
  `audit-chain-broken.md`, `killswitch-drain.md`, each written from the
  filed design, with first actions and an explicit end condition.
- This **CHANGELOG.md** and the executive summary in
  **RELEASE-SUMMARY.md**.

### Known limits of this release (as filed)

- The API server is not implemented in v0.1 (`serve` stub, above); the
  roadmap in the README assigns State Bus, Policy Engine, Scheduler,
  HITL, and telemetry to v0.2–v0.6.
- Module status in the README stands as filed: the seven core modules are
  marked *Design* except where the skeleton code above implements them.
- ADR-0002 (LLM-based decomposition) is deferred to v1.1 and is opt-in
  only when it lands.
