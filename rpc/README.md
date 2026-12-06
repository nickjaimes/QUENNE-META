# QUENNE-META gRPC API

Protobuf definitions for the two normative gRPC services described in
[QM-TS-001 §9.7](../docs/QM-TS-001.md).

| File | Package | Service |
|---|---|---|
| [`quenne_common.proto`](quenne_common.proto) | `quenne.common.v1` | shared types + enums |
| [`quenne_meta.proto`](quenne_meta.proto) | `quenne.meta.v1` | `MetaService` — control plane |
| [`quenne_subsystem.proto`](quenne_subsystem.proto) | `quenne.subsystem.v1` | `SubsystemService` — every subsystem MUST implement |

## Generate clients and stubs

```bash
# one-time
brew install bufbuild/buf/buf        # or: go install github.com/bufbuild/buf/cmd/buf@latest

# inside rpc/
buf lint
buf generate
```

Output:

· gen/python/ — Python (protoc + grpcio)
· gen/go/ — Go (protoc-gen-go + protoc-gen-go-grpc)
· gen/ts/ — TypeScript (optional)

## gRPC server address and transport

· META listens on :9090 (gRPC) alongside :8080 (REST). Both are backed by the same components.
· Subsystems listen on their manifest's interfaces.rpc endpoint, which MUST be reachable over mTLS with a SPIFFE identity of the form spiffe://quenne/<subsystem-name>.
· gRPC inter-service auth uses SPIFFE mTLS; external clients use OIDC bearer (mapped by META to a client identity and propagated via CallContext.tenant).

## Conformance

Run the CLI conformance checker against any subsystem:

```bash
quenne-meta conformance \
  --manifest ./manifests/example-quenne-llm.yaml \
  --endpoint quenne-llm.internal:443
```

See tests/conformance/ (deliverable #4) for the full test harness.
