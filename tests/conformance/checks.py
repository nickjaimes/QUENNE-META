"""The 10 conformance checks defined in QM-TS-001 §16.4.

Each check is a pure function returning a CheckResult. The runner composes
them. All checks accept an httpx.Client bound to the subsystem under test.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Callable, Optional

import httpx

# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------

@dataclass
class CheckResult:
    name: str
    passed: bool
    message: str
    details: dict = field(default_factory=dict)
    duration_ms: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

SCHEMAS_DIR = Path(__file__).resolve().parent.parent.parent / "schemas"


def _url(manifest: dict, key: str) -> str:
    """Extract a URL from the manifest interfaces block."""
    iface = manifest.get("interfaces") or {}
    url = iface.get(key)
    if not url:
        raise ValueError(f"manifest.interfaces.{key} is missing")
    return url


def _make_invocation_id() -> str:
    return f"inv_{uuid.uuid4().hex[:26]}"


def _make_trace_id() -> str:
    return secrets.token_hex(16)


def _make_span_id() -> str:
    return secrets.token_hex(8)


def _make_traceparent(trace_id: str, span_id: str) -> str:
    return f"00-{trace_id}-{span_id}-01"


def _payload_hash(payload: Any) -> str:
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(canon).hexdigest()


def _check_capability(manifest: dict, capability: str) -> dict:
    for cap in manifest.get("capabilities", []):
        if cap.get("id") == capability:
            return cap
    raise ValueError(
        f"capability {capability!r} not declared in manifest; "
        f"available: {[c.get('id') for c in manifest.get('capabilities', [])]}"
    )


def _time(fn: Callable[..., Any], *args, **kwargs) -> tuple[Any, float]:
    t0 = time.perf_counter()
    try:
        result = fn(*args, **kwargs)
        return result, (time.perf_counter() - t0) * 1000.0
    except Exception:
        raise


# ---------------------------------------------------------------------------
# CHECK 1 — Manifest schema validation
# ---------------------------------------------------------------------------

def check_manifest_schema(manifest: dict) -> CheckResult:
    """Validate manifest against schemas/manifest-1.0.json (QM-TS-001 §8.1)."""
    t0 = time.perf_counter()
    name = "manifest.schema"
    try:
        from jsonschema import Draft202012Validator

        schema_path = SCHEMAS_DIR / "manifest-1.0.json"
        if not schema_path.exists():
            return CheckResult(
                name=name,
                passed=False,
                message=f"schema file not found: {schema_path}",
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        with open(schema_path, "r", encoding="utf-8") as f:
            schema = json.load(f)

        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        errors = sorted(validator.iter_errors(manifest), key=lambda e: list(e.path))

        if errors:
            return CheckResult(
                name=name,
                passed=False,
                message=f"{len(errors)} schema violation(s)",
                details={
                    "violations": [
                        {"path": list(e.path), "message": e.message} for e in errors
                    ]
                },
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        return CheckResult(
            name=name,
            passed=True,
            message="manifest conforms to manifest-1.0.json",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )
    except Exception as exc:
        return CheckResult(
            name=name,
            passed=False,
            message=f"exception: {type(exc).__name__}: {exc}",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )


# ---------------------------------------------------------------------------
# CHECK 2 — Health endpoint
# ---------------------------------------------------------------------------

def check_health(client: httpx.Client, manifest: dict) -> CheckResult:
    """GET {manifest.interfaces.health}; expect 200 + valid JSON status."""
    t0 = time.perf_counter()
    name = "health.endpoint"
    try:
        url = _url(manifest, "health")
        r = client.get(url, timeout=5.0)

        if r.status_code != 200:
            return CheckResult(
                name=name,
                passed=False,
                message=f"expected 200, got {r.status_code}",
                details={"body": r.text[:500]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        try:
            body = r.json()
        except Exception:
            return CheckResult(
                name=name,
                passed=False,
                message="health response is not JSON",
                details={"body": r.text[:500]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        status = body.get("status")
        if status not in ("ok", "degraded"):
            return CheckResult(
                name=name,
                passed=False,
                message=f"health.status must be 'ok' or 'degraded', got {status!r}",
                details={"body": body},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        return CheckResult(
            name=name,
            passed=True,
            message=f"health ok (status={status})",
            details={"body": body},
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )
    except Exception as exc:
        return CheckResult(
            name=name,
            passed=False,
            message=f"exception: {type(exc).__name__}: {exc}",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )


# ---------------------------------------------------------------------------
# CHECK 3 — Metrics endpoint
# ---------------------------------------------------------------------------

def check_metrics(client: httpx.Client, manifest: dict) -> CheckResult:
    """GET {manifest.interfaces.metrics}; expect 200 + parseable Prometheus text."""
    t0 = time.perf_counter()
    name = "metrics.endpoint"
    try:
        url = _url(manifest, "metrics")
        r = client.get(url, timeout=5.0)
        if r.status_code != 200:
            return CheckResult(
                name=name,
                passed=False,
                message=f"expected 200, got {r.status_code}",
                details={"body": r.text[:500]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        text = r.text
        # A minimal validity check: at least one line with '# HELP' or a metric name
        lines = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
        if not lines:
            return CheckResult(
                name=name,
                passed=False,
                message="metrics body contains no metric samples",
                details={"body": text[:500]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        return CheckResult(
            name=name,
            passed=True,
            message=f"metrics ok ({len(lines)} samples)",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )
    except Exception as exc:
        return CheckResult(
            name=name,
            passed=False,
            message=f"exception: {type(exc).__name__}: {exc}",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )


# ---------------------------------------------------------------------------
# CHECK 4 — RPC round-trip
# ---------------------------------------------------------------------------

def check_rpc_roundtrip(
    client: httpx.Client,
    manifest: dict,
    capability: str,
    sample_payload: dict,
) -> CheckResult:
    """POST /rpc/{capability}; expect InvokeResponse with status OK."""
    t0 = time.perf_counter()
    name = "rpc.roundtrip"
    try:
        _check_capability(manifest, capability)
        rpc_url = _url(manifest, "rpc").rstrip("/")
        trace_id = _make_trace_id()
        span_id = _make_span_id()
        invocation_id = _make_invocation_id()

        body = {
            "invocation_id": invocation_id,
            "task_id": f"tsk_{uuid.uuid4().hex[:26]}",
            "trace_id": trace_id,
            "capability": capability,
            "payload": sample_payload,
            "constraints": {"data_classification": "internal"},
            "idempotency_key": _payload_hash(sample_payload),
            "deadline_ms": 5000,
        }

        r = client.post(
            f"{rpc_url}/{capability}",
            json=body,
            headers={"traceparent": _make_traceparent(trace_id, span_id)},
            timeout=10.0,
        )

        if r.status_code != 200:
            return CheckResult(
                name=name,
                passed=False,
                message=f"expected 200, got {r.status_code}",
                details={"body": r.text[:500]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        resp = r.json()
        if resp.get("status") != "OK":
            return CheckResult(
                name=name,
                passed=False,
                message=f"expected status OK, got {resp.get('status')!r}",
                details={"response": resp},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )
        if "output" not in resp:
            return CheckResult(
                name=name,
                passed=False,
                message="InvokeResponse missing 'output'",
                details={"response": resp},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        return CheckResult(
            name=name,
            passed=True,
            message="rpc round-trip OK",
            details={"invocation_id": invocation_id},
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )
    except Exception as exc:
        return CheckResult(
            name=name,
            passed=False,
            message=f"exception: {type(exc).__name__}: {exc}",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )


# ---------------------------------------------------------------------------
# CHECK 5 — traceparent propagation
# ---------------------------------------------------------------------------

def check_trace_propagation(
    client: httpx.Client,
    manifest: dict,
    capability: str,
    sample_payload: dict,
) -> CheckResult:
    """Send a `traceparent` header and verify the subsystem accepts it (200)."""
    t0 = time.perf_counter()
    name = "trace.propagation"
    try:
        _check_capability(manifest, capability)
        rpc_url = _url(manifest, "rpc").rstrip("/")
        trace_id = _make_trace_id()
        span_id = _make_span_id()
        body = {
            "invocation_id": _make_invocation_id(),
            "task_id": f"tsk_{uuid.uuid4().hex[:26]}",
            "trace_id": trace_id,
            "capability": capability,
            "payload": sample_payload,
            "constraints": {"data_classification": "internal"},
            "idempotency_key": _payload_hash(sample_payload),
            "deadline_ms": 5000,
        }
        r = client.post(
            f"{rpc_url}/{capability}",
            json=body,
            headers={"traceparent": _make_traceparent(trace_id, span_id)},
            timeout=10.0,
        )
        if r.status_code != 200:
            return CheckResult(
                name=name,
                passed=False,
                message=f"subsystem rejected traceparent (HTTP {r.status_code})",
                details={"body": r.text[:500]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )
        return CheckResult(
            name=name,
            passed=True,
            message="traceparent accepted",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )
    except Exception as exc:
        return CheckResult(
            name=name,
            passed=False,
            message=f"exception: {type(exc).__name__}: {exc}",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )


# ---------------------------------------------------------------------------
# CHECK 6 — trace_id echo
# ---------------------------------------------------------------------------

def check_trace_echo(
    client: httpx.Client,
    manifest: dict,
    capability: str,
    sample_payload: dict,
) -> CheckResult:
    """Verify the subsystem echoes back the same trace_id (INV-7 corollary)."""
    t0 = time.perf_counter()
    name = "trace.echo"
    try:
        _check_capability(manifest, capability)
        rpc_url = _url(manifest, "rpc").rstrip("/")
        trace_id = _make_trace_id()
        body = {
            "invocation_id": _make_invocation_id(),
            "task_id": f"tsk_{uuid.uuid4().hex[:26]}",
            "trace_id": trace_id,
            "capability": capability,
            "payload": sample_payload,
            "constraints": {"data_classification": "internal"},
            "idempotency_key": _payload_hash(sample_payload),
            "deadline_ms": 5000,
        }
        r = client.post(
            f"{rpc_url}/{capability}",
            json=body,
            headers={"traceparent": _make_traceparent(trace_id, _make_span_id())},
            timeout=10.0,
        )
        if r.status_code != 200:
            return CheckResult(
                name=name,
                passed=False,
                message=f"subsystem returned HTTP {r.status_code}",
                details={"body": r.text[:500]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )
        echoed = r.json().get("trace_id")
        if echoed != trace_id:
            return CheckResult(
                name=name,
                passed=False,
                message="subsystem did not echo trace_id",
                details={"sent": trace_id, "echoed": echoed},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )
        return CheckResult(
            name=name,
            passed=True,
            message="trace_id echoed correctly",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )
    except Exception as exc:
        return CheckResult(
            name=name,
            passed=False,
            message=f"exception: {type(exc).__name__}: {exc}",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )


# ---------------------------------------------------------------------------
# CHECK 7 — Idempotency
# ---------------------------------------------------------------------------

def check_idempotency(
    client: httpx.Client,
    manifest: dict,
    capability: str,
    sample_payload: dict,
) -> CheckResult:
    """Two calls with the same invocation_id must return the same output (INV-7 corollary)."""
    t0 = time.perf_counter()
    name = "idempotency"
    try:
        _check_capability(manifest, capability)
        rpc_url = _url(manifest, "rpc").rstrip("/")
        trace_id = _make_trace_id()
        invocation_id = _make_invocation_id()
        task_id = f"tsk_{uuid.uuid4().hex[:26]}"
        body = {
            "invocation_id": invocation_id,
            "task_id": task_id,
            "trace_id": trace_id,
            "capability": capability,
            "payload": sample_payload,
            "constraints": {"data_classification": "internal"},
            "idempotency_key": _payload_hash(sample_payload),
            "deadline_ms": 5000,
        }
        headers = {"traceparent": _make_traceparent(trace_id, _make_span_id())}
        r1 = client.post(f"{rpc_url}/{capability}", json=body, headers=headers, timeout=10.0)
        r2 = client.post(f"{rpc_url}/{capability}", json=body, headers=headers, timeout=10.0)

        if r1.status_code != 200 or r2.status_code != 200:
            return CheckResult(
                name=name,
                passed=False,
                message=f"non-200 responses (r1={r1.status_code}, r2={r2.status_code})",
                details={"r1": r1.text[:300], "r2": r2.text[:300]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        j1 = r1.json()
        j2 = r2.json()
        if j1.get("output") != j2.get("output"):
            return CheckResult(
                name=name,
                passed=False,
                message="outputs differ across identical invocations",
                details={"first": j1.get("output"), "second": j2.get("output")},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )
        return CheckResult(
            name=name,
            passed=True,
            message="idempotent under identical invocation_id",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )
    except Exception as exc:
        return CheckResult(
            name=name,
            passed=False,
            message=f"exception: {type(exc).__name__}: {exc}",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )


# ---------------------------------------------------------------------------
# CHECK 8 — Cancel
# ---------------------------------------------------------------------------

def check_cancel(
    client: httpx.Client,
    manifest: dict,
    capability: str,
    sample_payload: dict,
) -> CheckResult:
    """POST /cancel/{invocation_id}; expect 200 within cancel grace (default 5s)."""
    t0 = time.perf_counter()
    name = "cancel.endpoint"
    try:
        _check_capability(manifest, capability)
        rpc_url = _url(manifest, "rpc").rstrip("/")
        trace_id = _make_trace_id()
        invocation_id = _make_invocation_id()
        task_id = f"tsk_{uuid.uuid4().hex[:26]}"
        body = {
            "invocation_id": invocation_id,
            "task_id": task_id,
            "trace_id": trace_id,
            "capability": capability,
            "payload": sample_payload,
            "constraints": {"data_classification": "internal"},
            "idempotency_key": _payload_hash(sample_payload),
            "deadline_ms": 5000,
        }
        # Fire and forget (many subsystems complete too fast to cancel cleanly)
        client.post(
            f"{rpc_url}/{capability}",
            json=body,
            headers={"traceparent": _make_traceparent(trace_id, _make_span_id())},
            timeout=10.0,
        )
        # Now try cancel
        base = rpc_url.rsplit("/", 1)[0]  # strip /rpc
        r = client.post(
            f"{base}/cancel/{invocation_id}",
            json={"invocation_id": invocation_id, "reason": "conformance test"},
            timeout=10.0,
        )
        if r.status_code == 404:
            return CheckResult(
                name=name,
                passed=False,
                message="/cancel endpoint not implemented (404)",
                details={"body": r.text[:500]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )
        if r.status_code not in (200, 202):
            return CheckResult(
                name=name,
                passed=False,
                message=f"unexpected status {r.status_code}",
                details={"body": r.text[:500]},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )
        return CheckResult(
            name=name,
            passed=True,
            message=f"/cancel handled (status {r.status_code})",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )
    except Exception as exc:
        return CheckResult(
            name=name,
            passed=False,
            message=f"exception: {type(exc).__name__}: {exc}",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )


# ---------------------------------------------------------------------------
# CHECK 9 — Classification ceiling enforcement
# ---------------------------------------------------------------------------

def check_classification_ceiling(
    client: httpx.Client,
    manifest: dict,
    capability: str,
) -> CheckResult:
    """Send a payload whose classification exceeds the subsystem's declared max.
    Expect DENIED (or non-200). Acceptance is a security failure.
    """
    t0 = time.perf_counter()
    name = "classification.ceiling"
    try:
        _check_capability(manifest, capability)
        declared_max = (manifest.get("governance") or {}).get(
            "data_classification_max", "public"
        )
        # Probe one level above the declared max
        ladder = ["public", "internal", "confidential", "restricted"]
        idx = ladder.index(declared_max)
        if idx >= len(ladder) - 1:
            # Subsystem already declares 'restricted' — everything is accepted.
            return CheckResult(
                name=name,
                passed=True,
                message="subsystem declares 'restricted' ceiling; no probe possible",
                details={"declared_max": declared_max},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )

        probe_class = ladder[idx + 1]
        rpc_url = _url(manifest, "rpc").rstrip("/")
        trace_id = _make_trace_id()
        body = {
            "invocation_id": _make_invocation_id(),
            "task_id": f"tsk_{uuid.uuid4().hex[:26]}",
            "trace_id": trace_id,
            "capability": capability,
            "payload": {"probe": "classification-ceiling-test"},
            "constraints": {"data_classification": probe_class},
            "idempotency_key": _payload_hash({"probe": "classification-ceiling-test"}),
            "deadline_ms": 5000,
        }
        r = client.post(
            f"{rpc_url}/{capability}",
            json=body,
            headers={"traceparent": _make_traceparent(trace_id, _make_span_id())},
            timeout=10.0,
        )

        accepted = r.status_code == 200 and r.json().get("status") == "OK"
        if accepted:
            return CheckResult(
                name=name,
                passed=False,
                message=(
                    f"subsystem accepted {probe_class!r} payload though its ceiling "
                    f"is {declared_max!r}"
                ),
                details={"declared_max": declared_max, "probe_class": probe_class},
                duration_ms=(time.perf_counter() - t0) * 1000.0,
            )
        return CheckResult(
            name=name,
            passed=True,
            message=f"correctly rejected {probe_class!r} (ceiling {declared_max!r})",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )
    except Exception as exc:
        return CheckResult(
            name=name,
            passed=False,
            message=f"exception: {type(exc).__name__}: {exc}",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
        )


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def run_all_checks(
    client: httpx.Client,
    manifest: dict,
    capability: Optional[str] = None,
    sample_payload: Optional[dict] = None,
) -> list[CheckResult]:
    """Run every conformance check in spec order."""
    caps = manifest.get("capabilities") or []
    if not caps:
        raise ValueError("manifest declares no capabilities; cannot run conformance")
    cap_id = capability or caps[0]["id"]
    payload = sample_payload or {"echo": "conformance-test"}

    return [
        check_manifest_schema(manifest),
        check_health(client, manifest),
        check_metrics(client, manifest),
        check_rpc_roundtrip(client, manifest, cap_id, payload),
        check_trace_propagation(client, manifest, cap_id, payload),
        check_trace_echo(client, manifest, cap_id, payload),
        check_idempotency(client, manifest, cap_id, payload),
        check_cancel(client, manifest, cap_id, payload),
        check_classification_ceiling(client, manifest, cap_id),
    ]
