"""A minimal, in-memory reference subsystem that satisfies the Subsystem Contract.

This is *not* a production subsystem. It exists to:
  - exercise the conformance suite end-to-end without real network
  - serve as a worked example for subsystem authors (QM-TS-001 §18.2)
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from typing import Any

import httpx

BASE_URL = "http://mock-subsystem.local"


class MockSubsystem:
    """Reference implementation. Bind it to httpx.MockTransport for tests."""

    def __init__(
        self,
        name: str = "quenne-echo",
        version: str = "0.1.0",
        domain: str = "cloud",
        capabilities: list[dict] | None = None,
        data_classification_max: str = "internal",
    ):
        self.name = name
        self.version = version
        self.domain = domain
        self.capabilities = capabilities or [
            {
                "id": "echo.run",
                "version": "1.x",
                "inputs": ["payload"],
                "outputs": ["echo"],
                "qos": {"p50_ms": 1, "p99_ms": 5},
            }
        ]
        self.data_classification_max = data_classification_max
        self._invocations: dict[str, dict] = {}   # invocation_id → InvokeResponse
        self._payloads: dict[str, str] = {}       # invocation_id → payload_hash
        self._cancelled: set[str] = set()
        self._request_log: list[httpx.Request] = []

    # -- manifest --------------------------------------------------------

    def manifest(self) -> dict:
        return {
            "schema_version": "1.0",
            "name": self.name,
            "version": self.version,
            "description": "QUENNE reference echo subsystem (conformance testing)",
            "maintainers": [{"name": "Conformance Suite"}],
            "domain": self.domain,
            "capabilities": self.capabilities,
            "resources": {"compute": {"type": "cpu", "count": 1, "memory_gb": 1}},
            "governance": {
                "data_classification_max": self.data_classification_max,
                "requires_human_approval": False,
                "approvers": [],
                "on_interrupt": "safe_hold",
            },
            "interfaces": {
                "rpc":     f"{BASE_URL}/rpc",
                "health":  f"{BASE_URL}/health",
                "metrics": f"{BASE_URL}/metrics",
                "auth":    "spiffe://quenne/echo",
            },
        }

    # -- handler ---------------------------------------------------------

    def handle(self, request: httpx.Request) -> httpx.Response:
        self._request_log.append(request)
        path = request.url.path

        if path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        if path == "/metrics":
            return httpx.Response(
                200,
                text=(
                    "# HELP quenne_subsystem_invocations_total Total invocations\n"
                    "# TYPE quenne_subsystem_invocations_total counter\n"
                    f"quenne_subsystem_invocations_total {len(self._invocations)}\n"
                ),
            )
        if path.startswith("/rpc/"):
            return self._handle_rpc(request)
        if path.startswith("/cancel/"):
            return self._handle_cancel(request)

        return httpx.Response(404, json={"error": "not found", "path": path})

    def _handle_rpc(self, request: httpx.Request) -> httpx.Response:
        try:
            body = json.loads(request.content)
        except Exception:
            return httpx.Response(400, json={"status": "ERROR", "error": "bad json"})

        # 1. classification ceiling
        cls = (body.get("constraints") or {}).get("data_classification", "public")
        if not self._classification_allowed(cls):
            return httpx.Response(
                200,
                json={
                    "invocation_id": body.get("invocation_id", ""),
                    "status": "DENIED",
                    "trace_id": body.get("trace_id", ""),
                    "error": f"classification {cls!r} exceeds ceiling "
                             f"{self.data_classification_max!r}",
                },
            )

        # 2. idempotency
        inv_id = body.get("invocation_id", "")
        payload = body.get("payload") or {}
        payload_hash = _hash(payload)
        if inv_id in self._invocations:
            prior_hash = self._payloads.get(inv_id)
            if prior_hash != payload_hash:
                return httpx.Response(
                    409,
                    json={"error": {"code": "IDEMPOTENCY_CONFLICT"}},
                )
            # Return cached response (idempotent)
            cached = dict(self._invocations[inv_id])
            cached["trace_id"] = body.get("trace_id", cached.get("trace_id", ""))
            return httpx.Response(200, json=cached)

        # 3. normal execution
        response = {
            "invocation_id": inv_id,
            "status": "OK",
            "output": {"echo": payload, "capability": body.get("capability")},
            "trace_id": body.get("trace_id", ""),
            "error": None,
        }
        self._invocations[inv_id] = response
        self._payloads[inv_id] = payload_hash
        return httpx.Response(200, json=response)

    def _handle_cancel(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        invocation_id = path.rsplit("/", 1)[-1]
        self._cancelled.add(invocation_id)
        return httpx.Response(
            200,
            json={"cancelled": True, "status": "CANCELLED"},
        )

    def _classification_allowed(self, cls: str) -> bool:
        ladder = ["public", "internal", "confidential", "restricted"]
        try:
            return ladder.index(cls) <= ladder.index(self.data_classification_max)
        except ValueError:
            return False

    # -- helpers ---------------------------------------------------------

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self.handle))


def _hash(payload: Any) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
