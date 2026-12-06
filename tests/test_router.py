"""Router/Registry tests — plans must validate against schemas/plan.json."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from quenne_meta.registry import CapabilityRegistry
from quenne_meta.router import NoCapabilityError, TaskRouter

REPO = Path(__file__).resolve().parent.parent
EXAMPLE = REPO / "manifests" / "example-quenne-llm.yaml"
PLAN_SCHEMA = REPO / "schemas" / "plan.json"


@pytest.fixture
def router():
    reg = CapabilityRegistry.from_manifest_files([str(EXAMPLE)])
    return TaskRouter(reg)


def test_plan_is_schema_valid(router):
    plan = router.plan({"capability": "text.generate"}, trace_id="0" * 32)
    schema = json.loads(PLAN_SCHEMA.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(plan))
    assert not errors, [e.message for e in errors]
    assert plan["steps"][0]["subsystem"] == "quenne-llm@1.4.0"


def test_plan_is_deterministic(router):
    task = {"capability": "text.reason", "task_id": "tsk_" + "a" * 26}
    p1 = router.plan(task, trace_id="f" * 32)
    p2 = router.plan(task, trace_id="f" * 32)
    assert p1 == p2  # INV-8: same input → same plan, same hash


def test_unknown_capability_raises(router):
    with pytest.raises(NoCapabilityError):
        router.plan({"capability": "vision.ocr"}, trace_id="0" * 32)


def test_version_matching(router):
    plan = router.plan(
        {"capability": "text.generate", "version": "1"}, trace_id="0" * 32
    )
    assert plan["steps"][0]["capability"] == "text.generate"
    with pytest.raises(NoCapabilityError):
        router.plan(
            {"capability": "text.generate", "version": "2"}, trace_id="0" * 32
        )
