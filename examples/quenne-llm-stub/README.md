# quenne-llm stub — a real subsystem example

A small, standard-library-only Python service that implements the full
QUENNE Subsystem Contract (§7) over **real HTTP** — the worked example for
subsystem authors, and the proof that the conformance suite passes against
a live network service, not only the in-process mock.

**Honest label:** this is a *stub*. Its capability replies are deterministic
templates (`[quenne-llm stub] deterministic reply to: …`). It is not a
language model and does not pretend to be one. What is real is the contract
surface:

- `GET /health` → `{"status": "ok"}`
- `GET /metrics` → Prometheus text with the invocation counter
- `POST /rpc/{capability}` → classification-ceiling enforcement (INV-1),
  idempotency with 409 on payload conflict, trace_id echo (INV-7)
- `POST /cancel/{invocation_id}` → cancellation acknowledgement

## Run it

```bash
python examples/quenne-llm-stub/server.py --port 8080
# quenne-llm stub listening on http://127.0.0.1:8080 (classification ceiling: internal)
```

## Prove it — conformance over real HTTP

```bash
pytest examples/quenne-llm-stub -v
# starts the stub on an ephemeral port and runs all 9 §16.4 checks
# through a real httpx client — no MockTransport anywhere
```

Or point the CLI runner at a running instance (the manifest's interfaces
already point at `127.0.0.1:8080`):

```bash
python -m tests.conformance.runner \
  --manifest examples/quenne-llm-stub/manifest.yaml \
  --endpoint http://127.0.0.1:8080
```

## Files

| File | Purpose |
|---|---|
| `server.py` | The stub service (stdlib only) |
| `manifest.yaml` | Its subsystem manifest — validates against `schemas/manifest-1.0.json` |
| `test_stub_conformance.py` | The live conformance proof |
