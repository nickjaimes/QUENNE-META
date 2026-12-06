# ADR-0002 — LLM-Based Task Decomposition

**Status:** ⏸️ Deferred to v1.1 (opt-in)
**Date:** 2026-12-06
**Deciders:** N. Santiago
**Related:** QM-TS-001 §6.2.4, §10.1, §10.2

## Context

Tasks that require capabilities from more than one subsystem must be decomposed into a DAG of steps (§6.2.4). Two implementation strategies exist:

1. **Rule-based:** The client declares requires[] and depends[]; the Router selects the best candidate per capability and builds a linear or DAG chain per the declared dependencies. Fully deterministic.
2. **LLM-based:** An LLM planner inspects the task description, reasons about which capabilities are needed, and proposes a decomposition. Non-deterministic unless strongly constrained.

Determinism is a first-class invariant (INV-8). LLM planners violate it by nature unless the model, prompt, temperature, and sampling seed are frozen and the tokenizer is deterministic — a fragile posture for a governance-critical layer.

## Decision

v1.0 ships rule-based decomposition only. An LLM-based planner is permitted in v1.1 but only under the following conditions:

· **Opt-in per task:** decomposition: "auto_llm" must be explicitly requested. The default remains "auto" (rule-based) or "none".
· **Determinism attestation:** the planner MUST use temperature 0, a frozen prompt hash, a pinned model version, and a seed. The resulting plan MUST carry planner_attestation: {model_hash, prompt_hash, seed, plan_hash}.
· **Validation layer:** The LLM's proposed plan MUST be validated against the registry — every capability in the plan must exist, and the DAG must be acyclic. Invalid plans are rejected with PLAN_INVALID.
· **Policy gate:** tasks using auto_llm MUST declare data_classification ≤ internal (LLM planners send the task description to a model that may be in a different trust domain).
· **Audit:** every LLM-produced plan records the planner attestation in the ledger.

## Consequences

**Positive**

· v1.0 preserves INV-8 determinism unconditionally.
· Users who need flexible decomposition get an explicit, audited, non-default path in v1.1.
· The attestation mechanism provides a route to reproducing an LLM-produced plan for audit purposes.

**Negative**

· v1.0 cannot handle tasks whose capability requirements aren't known by the client. Workaround: an upstream "planning subsystem" can itself be registered as a capability that returns a plan; META then executes that plan rule-based.
· LLM planner introduces a model-hosting requirement, a cost, and a new failure mode.

**Neutral**

· The planning subsystem pattern (above) is arguably more composable than baking LLMs into META.

## Alternatives Considered

| Alternative | Why rejected |
|---|---|
| LLM-based only | Violates INV-8; unsafe for regulated deployments |
| Rule-based only, permanently | Too inflexible for exploratory workflows |
| Hybrid with mandatory human review of LLM plans | Adds latency disproportionate to benefit; HITL is reserved for sensitive actions |
| External planner as a peer service (not baked into META) | Recommended pattern for v1.0 — a subsystem that returns plans; retained as the preferred alternative to v1.1 auto_llm |

## References

· QM-TS-001 §6.2.4 (Decomposition), §10.1 (Determinism), §10.2 (Determinism verification)
· ADR-0005 (Kill-switch unavailability) — for the principle that META prefers explicit, auditable mechanisms over implicit convenience
