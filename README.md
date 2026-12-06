# QUENN-META

# QUENNE-META

> **The meta-orchestrator for the QUENNE Stacked Intelligence ecosystem.**
> One control plane. Every subsystem. Unified routing, scheduling, governance, and observability.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-alpha-orange.svg)](#roadmap)
[![Ecosystem](https://img.shields.io/badge/QUENNE-Stacked%20Intelligence-blueviolet.svg)](#the-quenne-ecosystem)
[![Whitepaper](https://img.shields.io/badge/whitepaper-v1.0-blue.svg)](docs/QUENNE-META-WHITEPAPER.md)
[![Spec](https://img.shields.io/badge/spec-QM--TS--001%20v1.0.0-blue.svg)](docs/QM-TS-001.md)

---

## 📌 What is QUENNE-META?

QUENNE-META is the **top-level coordination layer** that sits above every subsystem in the QUENNE ecosystem — from the language models and the cognitive co-processor, to satellite compute, swarm infrastructure, medical AI, and planetary-defense systems.

Each QUENNE project is powerful on its own. **QUENNE-META makes them work as one system.**

It answers the questions no single subsystem can answer alone:

- *Which* subsystem should handle *this* task?
- *How much* compute, bandwidth, and energy should each get?
- *What state* does every system share, and how is it synchronized?
- *Which policies* constrain every autonomous action, everywhere?
- *How do we see* what the whole stack is doing, in real time?

> **In one line:** QUENNE-META is the **conductor** — it doesn't play the instruments, it makes them play in harmony.

---

## 🏛️ Position in the QUENNE Ecosystem
Here's a production-ready README.md for QUENNE-META. It's written to slot directly into your ecosystem, match your MIT licensing convention, and give contributors (and future-you) a clear map of the layer. Paste it straight into the new repo. 
‌
# QUENNE-META

> **The meta-orchestrator for the QUENNE Stacked Intelligence ecosystem.**
> One control plane. Every subsystem. Unified routing, scheduling, governance, and observability.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-alpha-orange.svg)](#roadmap)
[![Ecosystem](https://img.shields.io/badge/QUENNE-Stacked%20Intelligence-blueviolet.svg)](#the-quenne-ecosystem)

---

## 📌 What is QUENNE-META?

QUENNE-META is the **top-level coordination layer** that sits above every subsystem in the QUENNE ecosystem — from the language models and the cognitive co-processor, to satellite compute, swarm infrastructure, medical AI, and planetary-defense systems.

Each QUENNE project is powerful on its own. **QUENNE-META makes them work as one system.**

It answers the questions no single subsystem can answer alone:

- *Which* subsystem should handle *this* task?
- *How much* compute, bandwidth, and energy should each get?
- *What state* does every system share, and how is it synchronized?
- *Which policies* constrain every autonomous action, everywhere?
- *How do we see* what the whole stack is doing, in real time?

> **In one line:** QUENNE-META is the **conductor** — it doesn't play the instruments, it makes them play in harmony.

---

## 🏛️ Position in the QUENNE Ecosystem
 
┌──────────────────────────────────────────────────────────────┐
│                        QUENNE-META                            │
│   Task Router · Resource Scheduler · Policy Engine ·          │
│   State Bus · Observability · Human-in-the-Loop Gateway       │
└───────────────────────────┬──────────────────────────────────┘
│  (single control plane)
┌───────────────────┼───────────────────┐
▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│  QUENNE-LLM   │   │    QUENNE     │   │   QUENNE      │
│  (inference)  │   │  Processor    │   │  Satellite    │
│               │   │ (co-processor)│   │  Data Center  │
└───────────────┘   └───────────────┘   └───────────────┘
│                   │                   │
└───────────────────┼───────────────────┘
▼
┌───────────────────────────────────────┐
│   Other subsystems: RESILIENT-AI,      │
│   FORMICA swarms, Medical AI,          │
│   Project Sentinel, Photonic AI, …     │
└───────────────────────────────────────┘

QUENNE-META is **domain-agnostic**. It does not assume what a subsystem does — only that the subsystem exposes a standard *capability interface* (see [Subsystem Contract](#-subsystem-contract)).

---

## 🎯 Core Modules

| Module | Responsibility | Status |
|---|---|---|
| **Task Router** | Dispatches work to the correct subsystem based on capability, cost, latency, and policy | 🟡 Design |
| **Resource Scheduler** | Allocates compute, bandwidth, energy, and storage across edge / cloud / satellite / swarm | 🟡 Design |
| **State & Memory Bus** | Shared context layer so subsystems publish/subscribe to world state | 🟡 Design |
| **Policy Engine** | Declarative governance rules enforced uniformly across all subsystems | 🟡 Design |
| **Human-in-the-Loop Gateway** | Approval workflows and kill-switches for sensitive actions | 🟡 Design |
| **Observability Plane** | Unified telemetry, tracing, and audit ledger across the whole stack | 🟡 Design |
| **Capability Registry** | Service discovery and health for every connected subsystem | 🟡 Design |

Legend: 🟢 implemented · 🟡 design/in-progress · ⚪ planned

---

## 🧩 Subsystem Contract

Any QUENNE subsystem becomes META-addressable by implementing a minimal contract. This keeps the orchestrator **decoupled** from any individual repo.

```yaml
# subsystem.manifest.yaml
name: quenne-llm
version: 1.4.0
capabilities:
  - id: text.generate
    inputs:  [prompt, context]
    outputs: [text]
    cost_model: tokens
  - id: text.reason
    inputs:  [prompt]
    outputs: [plan]
resources:
  compute: gpu
  memory: 40GB
  energy_class: medium
governance:
  requires_human_approval: false
  data_classification: public
endpoint: https://quenne-llm.internal/rpc
health: https://quenne-llm.internal/health
 
META uses the manifest to route, schedule, and govern without hard-coding any subsystem's internals. 
 
⚡ Quick StartThe project is currently in design/alpha. The interface below is the target contract and will stabilize as modules land. 
Install (from source)
git clone https://github.com/nickjaimes/QUENNE-META.git
cd QUENNE-META
pip install -e .
 
Run the orchestrator
quenne-meta serve --config ./config/meta.yaml
 
Example config/meta.yaml
orchestrator:
  bind: 0.0.0.0:8080
  registry:
    - ./manifests/quenne-llm.yaml
    - ./manifests/quenne-processor.yaml
    - ./manifests/quenne-satellite.yaml
  policy:
    file: ./policies/default.rego
  state_bus:
    backend: redis
    url: redis://localhost:6379/0
  telemetry:
    backend: otel
    endpoint: http://localhost:4317
 
Submit a task
from quenne_meta import MetaClient

meta = MetaClient("http://localhost:8080")

result = meta.execute(
    capability="text.reason",
    payload={"prompt": "Draft a triage plan for the anomaly event."},
    constraints={
        "max_latency_ms": 2000,
        "requires_human_approval": True,
        "data_classification": "internal",
    },
)

print(result.output)
print(result.trace_id)   # full cross-subsystem trace
 
 
🏗️ Architecture Principles
1. Decoupled by contract — META knows capabilities, never internals.
2. Policy over convention — every action is checked by the Policy Engine, not by code paths.
3. Observable by default — no task runs without a trace and an audit entry.
4. Human-gated for risk — sensitive actions always route through the HITL Gateway.
5. Incrementally adoptable — you can connect one subsystem, then grow.
6. Backend-agnostic — state bus, telemetry, and registry are pluggable. 
 
🗺️ Roadmap
[ ] v0.1 — Skeleton: Capability Registry + Task Router (static routing)
[ ] v0.2 — State: State & Memory Bus (Redis backend) + shared context protocol
[ ] v0.3 — Governance: Policy Engine (Rego) + audit ledger
[ ] v0.4 — Scheduling: Resource Scheduler v1 (cost + latency aware)
[ ] v0.5 — Safety: Human-in-the-Loop Gateway + kill-switch
[ ] v0.6 — Observability: OpenTelemetry tracing across subsystems
[ ] v1.0 — Stable: frozen Subsystem Contract + SDK for Python & TypeScript 
 
🤝 Contributing
 
QUENNE-META is part of the open QUENNE Stacked Intelligence ecosystem. Contributions are welcome.
• Read CONTRIBUTING.md
• Follow the Subsystem Contract
• Open an issue with the meta label before large PRs 
 
📄 License
 
MIT © Nicolas E. Santiago — see LICENSE. 
 
🔗 Related Repositories
• QUENNE-LLM — language model subsystem
• QUENNE Processor — cognitive co-processor with hardware-enforced governance
• RESILIENT-AI — seven-layer resilience framework
• FORMICA — bio-inspired infrastructure & autonomous software swarms
• Project Sentinel — planetary defense
• QUENNE Satellite Data Center — orbital compute infrastructure
• …and the rest of the QUENNE ecosystem. 
‌QUENNE-META doesn't make the intelligence — it makes the intelligence a system.‌

---

### What to do next
1. **Create the repo** `QUENNE-META` (MIT license, matching your convention).
2. **Paste this README** as the root `README.md`.
3. **Add a stub `LICENSE`** (MIT, © Nicolas E. Santiago) and a placeholder `CONTRIBUTING.md`.
4. **Scaffold the tree** I'd suggest next:
 
QUENNE-META/
├── README.md
├── LICENSE
├── CONTRIBUTING.md
├── config/
│   └── meta.yaml
├── manifests/          # subsystem.manifest.yaml files
├── policies/           # .rego governance rules
├── quenne_meta/
│   ├── init.py
│   ├── router.py
│   ├── registry.py
│   ├── scheduler.py
│   ├── state_bus.py
│   ├── policy.py
│   └── telemetry.py
└── tests/

Want me to draft **`router.py` + `registry.py`** next (the first working v0.1 slice), or the **`subsystem.manifest.yaml` schema spec** so your existing repos can start registering? 🚀

