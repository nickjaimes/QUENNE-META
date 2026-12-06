"""Task Router (QM-TS-001 §8.3).

Turns a task into a deterministic Plan (schemas/plan.json). v0.1 scope:
direct capability routing — one step per task. Multi-step decomposition
is ADR-0002, deferred to v1.1; when it lands, plans gain steps, not a
new shape.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any, Optional

from .registry import CapabilityRegistry


class NoCapabilityError(Exception):
    """No registered subsystem offers the requested capability."""


def _canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


class TaskRouter:
    def __init__(self, registry: CapabilityRegistry):
        self.registry = registry

    def plan(self, task: dict, trace_id: str) -> dict:
        """Produce a schema-valid Plan for a task.

        task keys: capability (required), version, task_id, constraints,
        on_failure, policy_hooks.
        """
        capability = task.get("capability")
        if not capability:
            raise ValueError("task.capability is required")

        match = self.registry.find(capability, task.get("version"))
        if match is None:
            raise NoCapabilityError(
                f"no subsystem registered for capability {capability!r} "
                f"(version {task.get('version')!r}); "
                f"available: {self.registry.capabilities()}"
            )

        task_id = task.get("task_id") or f"tsk_{uuid.uuid4().hex[:26]}"

        step: dict[str, Any] = {
            "step_id": "s1",
            "capability": capability,
            "subsystem": match.subsystem_ref,
            "depends_on": [],
        }
        if task.get("constraints"):
            step["constraints"] = task["constraints"]
        if task.get("on_failure"):
            step["on_failure"] = task["on_failure"]
        if task.get("policy_hooks"):
            step["policy_hooks"] = task["policy_hooks"]

        steps = [step]
        plan_hash = "sha256:" + hashlib.sha256(_canonical(steps)).hexdigest()
        # Deterministic plan_id (INV-8): same steps + task → same plan.
        plan_id = "pln_" + hashlib.sha256(
            _canonical({"task_id": task_id, "steps": steps})
        ).hexdigest()[:26]

        return {
            "plan_id": plan_id,
            "task_id": task_id,
            "trace_id": trace_id,
            "steps": steps,
            "plan_hash": plan_hash,
        }
