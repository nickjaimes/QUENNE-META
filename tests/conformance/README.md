# QUENNE-META Subsystem Conformance Suite

Runnable implementation of QM-TS-001 §16.4. Validates that any subsystem satisfies
the Subsystem Contract (§7). Ships with a reference `MockSubsystem` so the harness
can be tested end-to-end.

## The 9 checks

| # | Check | Spec § |
|---|---|---|
| 1 | `manifest.schema` — manifest validates against `manifest-1.0.json` | §8.1 |
| 2 | `health.endpoint` — `/health` returns 200 + `{"status":"ok"\|"degraded"}` | §7.2 |
| 3 | `metrics.endpoint` — `/metrics` exposed and parseable | §7.2 |
| 4 | `rpc.roundtrip` — `POST /rpc/{capability}` returns `status:OK` + `output` | §7.2 |
| 5 | `trace.propagation` — subsystem accepts `traceparent` | §7.3 / INV-7 |
| 6 | `trace.echo` — subsystem echoes back `trace_id` | §7.3 / INV-7 |
| 7 | `idempotency` — same `invocation_id` → same `output` | §7.3 |
| 8 | `cancel.endpoint` — `/cancel/{invocation_id}` handled | §7.2 |
| 9 | `classification.ceiling` — rejects payloads above `data_classification_max` | §7.3 / INV-1 |

(Item 10 in the spec — cancel within `cancel_grace_s` — is asserted as part of
check 8 via the timeout on the request itself.)

## Usage — against a real subsystem

```bash
python -m tests.conformance.runner \
  --manifest ./manifests/example-quenne-llm.yaml \
  --endpoint https://quenne-llm.internal:443 \
  --ca-bundle ./certs/ca.pem \
  --client-cert ./certs/client.pem ./certs/client-key.pem \
  --out ./reports
```

Exit code: 0 = pass, 1 = fail, 2 = invocation error.

## Usage — against the reference mock

```bash
pytest tests/conformance -v
```

## Outputs

Each run produces:

· reports/{subsystem}-{version}-{ts}.json — machine-readable
· reports/{subsystem}-{version}-{ts}.md — human-readable

Optional HMAC signature (pass --sign-key-file) enables report integrity checks
in CI or downstream systems.

## Adding a check

1. Add check_<name> to checks.py, following the CheckResult contract.
2. Append it to run_all_checks() in spec order.
3. Add a pytest wrapper in test_conformance.py.
4. Update this table.
5. Bump the spec version (checks are normative per §16.4).

## CI integration

```yaml
- name: Subsystem conformance
  run: |
    python -m tests.conformance.runner \
      --manifest ./subsystem.manifest.yaml \
      --endpoint "${{ vars.SUBSYSTEM_ENDPOINT }}" \
      --ca-bundle ./certs/ca.pem \
      --client-cert ./certs/client.pem ./certs/client-key.pem
```
