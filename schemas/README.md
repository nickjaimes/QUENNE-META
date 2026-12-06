# QUENNE-META JSON Schemas

Authoritative JSON Schema files for the QUENNE-META wire models. Normative per
[QM-TS-001](../docs/QM-TS-001.md) §8.

| File | Describes | Spec § |
|---|---|---|
| [`manifest-1.0.json`](manifest-1.0.json) | Subsystem Manifest v1.0 | §7.3 / §8.1 |
| [`task.json`](task.json) | Client task request | §8.2 |
| [`plan.json`](plan.json) | Router-produced Plan | §8.3 |
| [`invoke-request.json`](invoke-request.json) | Router→Subsystem invocation | §8.4 |
| [`invoke-response.json`](invoke-response.json) | Subsystem→Router result | §8.4 |
| [`audit-entry.json`](audit-entry.json) | Audit ledger entry | §6.8.2 |
| [`approval-request.json`](approval-request.json) | HITL approval | §6.6.3 |

## Validate a document

### Python

```bash
pip install jsonschema
python -m jsonschema -i manifests/example-quenne-llm.yaml schemas/manifest-1.0.json
```

### Node

```bash
npx ajv-cli validate -s schemas/manifest-1.0.json -d "manifests/*.yaml" --strict=false
```

### CLI (bundled with quenne-meta)

```bash
quenne-meta validate --manifest ./manifests/example-quenne-llm.yaml
```

## Changing a schema

· Additive changes (new optional field) — patch version, safe.
· Removing or tightening — requires a new $id (e.g., manifest-1.1.json) and a
  corresponding entry in docs/QM-TS-001.md §15.
· Do not edit manifest-1.0.json in place after v1.0 ships. Add manifest-1.1.json.
