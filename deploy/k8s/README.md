# QUENNE-META — Kubernetes Deployment

Production-grade manifests for QM-TS-001 v1.0.0 (§14). Components:

| Component | Kind | Replicas | HA |
|---|---|---|---|
| `api` | Deployment | 3 | HPA 3→20, PDB min 2 |
| `router` | Deployment | 3 | HPA 3→15, PDB min 2 |
| `scheduler` | Deployment | 2 | PDB min 1 |
| `policy` (OPA) | Deployment | 2 | — |
| `statebus` (Redis) | StatefulSet | 3 | AOF, PVC 20 Gi |
| `audit` | StatefulSet | 2 | Merkle ledger, PVC 50 Gi |
| `hitl` | Deployment | 2 | PDB min 1 |
| `otel-collector` | Deployment | 1 | — |

All workloads run as non-root, drop all capabilities, use read-only root
filesystems, and communicate only over paths explicitly allowed by NetworkPolicies.

## Prerequisites

- Kubernetes ≥ 1.28
- `kubectl`, `kustomize` (built into `kubectl`)
- A default `StorageClass`
- `ingress-nginx` (optional, for external access)
- CSI driver for secrets (e.g., `secrets-store-csi-driver`) — recommended

## Install

```bash
# 1. Create the namespace and base config
kubectl apply -k deploy/k8s

# 2. Provide secrets (REQUIRED before pods will become Ready)
cp deploy/k8s/secret.example.yaml deploy/k8s/secret.yaml
$EDITOR deploy/k8s/secret.yaml
kubectl apply -f deploy/k8s/secret.yaml

# 3. Wait for rollout
kubectl -n quenne-meta rollout status deploy/api
kubectl -n quenne-meta rollout status deploy/router
kubectl -n quenne-meta rollout status deploy/scheduler
kubectl -n quenne-meta rollout status deploy/policy
kubectl -n quenne-meta rollout status deploy/hitl
kubectl -n quenne-meta rollout status statefulset/statebus
kubectl -n quenne-meta rollout status statefulset/audit

# 4. Smoke test
kubectl -n quenne-meta port-forward svc/api 8080:80 &
curl -sf http://localhost:8080/v1/healthz && echo OK
```

## Verify NetworkPolicies are enforcing

```bash
kubectl -n quenne-meta get networkpolicy
# You should see 10 policies: default-deny-all, allow-dns-egress, and one per workload
```

## Point META at subsystems

Subsystems live in namespaces labeled `quenne-subsystem=true`:

```bash
kubectl label namespace quenne-llm quenne-subsystem=true
```

The router's egress policy permits TCP/443 to any pod in a namespace with that
label. Adjust `netpol/router.yaml` if you use a different port.

## Configure observability

Edit `workload/otel/collector.yaml` to replace the `debug` exporter with your
real OTLP backend (Tempo, Jaeger, Honeycomb, Datadog, etc.), then:

```bash
kubectl -n quenne-meta rollout restart deploy/otel-collector
```

## Upgrade

```bash
# Update image tags in kustomization.yaml, then:
kubectl apply -k deploy/k8s
kubectl -n quenne-meta rollout status -w deploy/api
```

Blue/green (per QM-TS-001 §14.4 rollback): pin `newTag` per component and apply
the previous tag if error rate regresses within the first 5 minutes.

## Uninstall

```bash
kubectl delete -k deploy/k8s
kubectl delete pvc -n quenne-meta -l app.kubernetes.io/part-of=quenne-meta
```

**Warning:** deleting the audit StatefulSet PVCs destroys the local audit ledger.
The Merkle anchors stored externally (S3 Object Lock) remain, but re-hydration
from the anchor is a manual operation (see `docs/runbooks/audit-chain-broken.md`).

## Production hardening checklist

- [ ] Replace `secret.example.yaml` with a sealed/CSI-driven secret store
- [ ] Replace `debug` OTel exporter with your production backend
- [ ] Configure OIDC client ID/secret in the api env (this bundle reads only the secret; the client ID should be provided via ConfigMap overlay or env)
- [ ] Enable `ingress.yaml` and provision `quenne-meta-tls`
- [ ] Verify statebus has a real persistent StorageClass with `VolumeBindingWaitForFirstConsumer`
- [ ] Enable Prometheus scraping via a ServiceMonitor (not included; add per your stack)
- [ ] Confirm `quenne-meta` namespace PodSecurity `restricted` admission passes
- [ ] Run the conformance suite against a registered subsystem:
  `quenne-meta conformance --manifest … --endpoint … --ca-bundle …`

## Component reference

Each `workload/*/` directory contains exactly the K8s objects that component needs.
To inspect the rendered manifests without applying:

```bash
kubectl kustomize deploy/k8s | less
```

## Related

- QM-TS-001 §14 — Deployment topologies
- ADR-0005 — Kill-switch fail-open
- Runbooks — Operational procedures
