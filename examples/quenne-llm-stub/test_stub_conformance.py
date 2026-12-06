"""Live conformance test — the stub over real HTTP, no mocks.

Starts examples/quenne-llm-stub/server.py on an ephemeral port and runs
the full §16.4 suite against it through a real httpx client.
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

import httpx
import pytest
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

from server import make_server  # noqa: E402
from tests.conformance import run_all_checks  # noqa: E402
from tests.conformance.report import ConformanceReport  # noqa: E402


@pytest.fixture(scope="module")
def live_stub():
    server = make_server("127.0.0.1", 0)  # ephemeral port
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    manifest = yaml.safe_load((HERE / "manifest.yaml").read_text(encoding="utf-8"))
    base = f"http://127.0.0.1:{port}"
    manifest["interfaces"] = {
        "rpc": f"{base}/rpc",
        "health": f"{base}/health",
        "metrics": f"{base}/metrics",
        "auth": "spiffe://quenne/llm-stub",
    }
    yield manifest, base
    server.shutdown()


def test_stub_passes_full_conformance_over_http(live_stub):
    manifest, base = live_stub
    with httpx.Client(timeout=10.0, trust_env=False) as client:
        results = run_all_checks(
            client,
            manifest,
            capability="text.generate",
            sample_payload={"prompt": "Hello QUENNE"},
        )
    report = ConformanceReport.from_results(manifest, base, results)
    assert report.passed, report.to_markdown()
    assert report.summary["passed"] == 9
