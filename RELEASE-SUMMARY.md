# QUENNE-META v0.1.0 — Executive Summary

**Release:** v0.1.0 · **Date:** 2026-12-13 · **Repository:** nickjaimes/QUENNE-META

## In one line

QUENNE-META is the conductor for the QUENNE ecosystem — one control plane
that routes work to the right subsystem, governs every action by policy,
and records everything in a tamper-evident audit ledger. It does not play
the instruments; it makes them play in harmony.

## What v0.1.0 is

The first tagged release. It closes the design phase and ships the working
skeleton the rest of the system will grow on:

- **The design is complete and written down.** A whitepaper (v1.0) and a
  full normative specification (QM-TS-001 v1.0.0) define every component —
  Task Router, Resource Scheduler, State & Memory Bus, Policy Engine,
  Human-in-the-Loop Gateway, Kill-Switch Controller, Audit Ledger — plus
  the failure rules and service levels each one must meet. Seven
  architecture decisions are recorded with their reasons (six accepted;
  LLM-based task decomposition deliberately deferred to v1.1).
- **The first code works.** A Capability Registry that loads subsystem
  manifests, and a Task Router that turns a task into a deterministic
  plan — the same input always produces the same plan, so behaviour can
  be regression-tested and explained.
- **The contract is enforceable today.** The JSON Schemas and gRPC
  contracts every subsystem must speak are filed, and a runnable
  conformance suite checks a candidate subsystem against them in 9 tests.
  A small example subsystem passes the whole suite over real HTTP, proving
  the contract is not just paper.
- **It can be deployed.** A production Kubernetes bundle — all eight
  workloads, locked-down networking, autoscaling, and telemetry — is
  ready to apply.
- **It can be operated.** The four incident runbooks the specification
  calls for (API errors, policy outage, audit-chain break, kill-switch
  drain) are written, each with first actions and a clear condition that
  ends the incident.

## The safety posture, in plain words

Three rules run through the whole design. If the policy engine cannot be
reached, work is refused rather than allowed unchecked. If the audit
ledger cannot write, work stops rather than happening unrecorded. And a
scoped kill-switch can contain any part of the system within one second —
with critical work (medical, orbital, physical actuation) allowed to
finish its current step safely instead of being frozen mid-motion. The
single deliberate exception is the kill-switch controller itself: if it
goes down, the last-known state holds for a bounded ten minutes so its
outage cannot take the whole platform with it.

## What v0.1.0 is not

The orchestrator's live server is not in this release — `serve` is an
honest stub that says so. The remaining modules (State Bus, Policy
Engine, Scheduler, HITL Gateway, end-to-end telemetry) are fully
specified and staged on the roadmap as v0.2 through v0.6, leading to a
frozen v1.0 Subsystem Contract. Nothing in this release claims otherwise.

## Where to look

| Question | Document |
|---|---|
| Why does this exist? | `docs/QUENNE-META-WHITEPAPER.md` |
| How exactly does it work? | `docs/QM-TS-001.md` |
| Why was it decided this way? | `docs/adr/` |
| What changed in this release? | `CHANGELOG.md` |
| Something is broken — what do I do? | `docs/runbooks/` |
| How do I deploy it? | `deploy/k8s/README.md` |
