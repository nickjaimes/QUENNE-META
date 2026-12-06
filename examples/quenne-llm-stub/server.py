"""quenne-llm stub — a real (non-mock) QUENNE subsystem over real HTTP.

An honest stub: it implements the full Subsystem Contract (§7) — health,
metrics, RPC, cancel, classification ceiling, idempotency, trace echo —
and answers capabilities with deterministic templated replies. It is
NOT a language model; it exists so the conformance suite can be proven
against a live network service, and so subsystem authors have a worked
example that runs outside a test harness.

Standard library only. Run:
    python server.py [--host 127.0.0.1] [--port 8080] [--ceiling internal]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

LADDER = ["public", "internal", "confidential", "restricted"]


def _payload_hash(payload: Any) -> str:
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(canon).hexdigest()


class StubState:
    def __init__(self, ceiling: str = "internal"):
        self.ceiling = ceiling
        self.invocations: dict[str, dict] = {}
        self.payload_hashes: dict[str, str] = {}
        self.cancelled: set[str] = set()
        self.lock = threading.Lock()

    def classification_allowed(self, cls: str) -> bool:
        try:
            return LADDER.index(cls) <= LADDER.index(self.ceiling)
        except ValueError:
            return False


def _stub_output(capability: str, payload: dict) -> dict:
    """Deterministic templated replies — honest stub behaviour."""
    if capability == "text.generate":
        prompt = str(payload.get("prompt", ""))
        return {
            "text": f"[quenne-llm stub] deterministic reply to: {prompt[:80]}",
            "capability": capability,
            "stub": True,
        }
    if capability == "text.reason":
        prompt = str(payload.get("prompt", ""))
        return {
            "plan": [f"step 1: consider {prompt[:60]}", "step 2: answer directly"],
            "capability": capability,
            "stub": True,
        }
    return {"echo": payload, "capability": capability, "stub": True}


def make_handler(state: StubState):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # keep the console clean
            pass

        def _send(self, code: int, body: Any, content_type: str = "application/json"):
            if isinstance(body, (dict, list)):
                raw = json.dumps(body).encode()
            else:
                raw = str(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path == "/health":
                self._send(200, {"status": "ok"})
            elif self.path == "/metrics":
                with state.lock:
                    n = len(state.invocations)
                self._send(
                    200,
                    "# HELP quenne_subsystem_invocations_total Total invocations\n"
                    "# TYPE quenne_subsystem_invocations_total counter\n"
                    f"quenne_subsystem_invocations_total {n}\n",
                    content_type="text/plain; version=0.0.4",
                )
            else:
                self._send(404, {"error": "not found", "path": self.path})

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                body = json.loads(raw or b"{}")
            except Exception:
                self._send(400, {"status": "ERROR", "error": "bad json"})
                return

            if self.path.startswith("/rpc/"):
                self._rpc(body)
            elif self.path.startswith("/cancel/"):
                invocation_id = self.path.rsplit("/", 1)[-1]
                with state.lock:
                    state.cancelled.add(invocation_id)
                self._send(200, {"cancelled": True, "status": "CANCELLED"})
            else:
                self._send(404, {"error": "not found", "path": self.path})

        def _rpc(self, body: dict):
            capability = self.path[len("/rpc/"):]
            payload = body.get("payload") or {}
            inv_id = body.get("invocation_id", "")
            trace_id = body.get("trace_id", "")

            # 1. classification ceiling (INV-1)
            cls = (body.get("constraints") or {}).get("data_classification", "public")
            if not state.classification_allowed(cls):
                self._send(200, {
                    "invocation_id": inv_id,
                    "status": "DENIED",
                    "trace_id": trace_id,
                    "error": f"classification {cls!r} exceeds ceiling {state.ceiling!r}",
                })
                return

            # 2. idempotency (§7.3)
            phash = _payload_hash(payload)
            with state.lock:
                if inv_id in state.invocations:
                    if state.payload_hashes.get(inv_id) != phash:
                        self._send(409, {"error": {"code": "IDEMPOTENCY_CONFLICT"}})
                        return
                    cached = dict(state.invocations[inv_id])
                    cached["trace_id"] = trace_id
                    self._send(200, cached)
                    return

                # 3. execute (stub)
                response = {
                    "invocation_id": inv_id,
                    "status": "OK",
                    "output": _stub_output(capability, payload),
                    "trace_id": trace_id,
                    "error": None,
                }
                state.invocations[inv_id] = response
                state.payload_hashes[inv_id] = phash
            self._send(200, response)

    return Handler


def make_server(host: str = "127.0.0.1", port: int = 8080, ceiling: str = "internal"):
    state = StubState(ceiling=ceiling)
    return ThreadingHTTPServer((host, port), make_handler(state))


def main() -> int:
    p = argparse.ArgumentParser(prog="quenne-llm-stub")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--ceiling", default="internal", choices=LADDER)
    args = p.parse_args()
    server = make_server(args.host, args.port, args.ceiling)
    print(f"quenne-llm stub listening on http://{args.host}:{args.port} "
          f"(classification ceiling: {args.ceiling})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
