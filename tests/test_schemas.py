"""Validate that all shipped schemas parse and required sample instances conform."""
import json
from pathlib import Path

import pytest
import yaml

SCHEMAS = Path(__file__).resolve().parent.parent / "schemas"

FILES = [
    "manifest-1.0.json",
    "task.json",
    "plan.json",
    "invoke-request.json",
    "invoke-response.json",
    "audit-entry.json",
    "approval-request.json",
]

@pytest.mark.parametrize("name", FILES)
def test_schema_parses(name):
    with open(SCHEMAS / name, "r", encoding="utf-8") as f:
        doc = json.load(f)
    assert "$schema" in doc
    assert "$id" in doc


def test_example_manifest_is_valid():
    from jsonschema import Draft202012Validator

    with open(SCHEMAS / "manifest-1.0.json", "r", encoding="utf-8") as f:
        schema = json.load(f)
    Draft202012Validator.check_schema(schema)

    example = Path(__file__).resolve().parent.parent / "manifests" / "example-quenne-llm.yaml"
    with open(example, "r", encoding="utf-8") as f:
        doc = yaml.safe_load(f)

    errors = list(Draft202012Validator(schema).iter_errors(doc))
    assert not errors, f"example manifest fails schema: {[e.message for e in errors]}"
