"""End-to-end conformance test — runs the full suite against the reference subsystem."""
from __future__ import annotations

import pytest

from . import (
    check_manifest_schema,
    check_health,
    check_metrics,
    check_rpc_roundtrip,
    check_trace_propagation,
    check_trace_echo,
    check_idempotency,
    check_cancel,
    check_classification_ceiling,
    run_all_checks,
)
from .report import ConformanceReport


def test_manifest_schema(manifest):
    r = check_manifest_schema(manifest)
    assert r.passed, r.message


def test_health(client, manifest):
    r = check_health(client, manifest)
    assert r.passed, r.message


def test_metrics(client, manifest):
    r = check_metrics(client, manifest)
    assert r.passed, r.message


def test_rpc_roundtrip(client, manifest):
    r = check_rpc_roundtrip(client, manifest, "echo.run", {"hi": 1})
    assert r.passed, r.message


def test_trace_propagation(client, manifest):
    r = check_trace_propagation(client, manifest, "echo.run", {"hi": 1})
    assert r.passed, r.message


def test_trace_echo(client, manifest):
    r = check_trace_echo(client, manifest, "echo.run", {"hi": 1})
    assert r.passed, r.message


def test_idempotency(client, manifest):
    r = check_idempotency(client, manifest, "echo.run", {"hi": 1})
    assert r.passed, r.message


def test_cancel(client, manifest):
    r = check_cancel(client, manifest, "echo.run", {"hi": 1})
    assert r.passed, r.message


def test_classification_ceiling(client, manifest):
    r = check_classification_ceiling(client, manifest, "echo.run")
    assert r.passed, r.message


def test_full_suite_and_report(client, manifest, tmp_path):
    results = run_all_checks(client, manifest)
    report = ConformanceReport.from_results(manifest, "mock://reference", results)
    assert report.passed, report.to_markdown()

    json_path, md_path = report.write(tmp_path)
    assert json_path.exists()
    assert md_path.exists()

    # HMAC signing round-trip
    key = b"test-key-1234"
    signed = ConformanceReport.from_results(manifest, "mock://reference", results, key)
    assert signed.verify(key)
    assert not signed.verify(b"wrong-key")


def test_report_detects_failures(client, manifest):
    """Deliberately break a check and confirm the report reflects it."""
    # Break the classification ceiling — set max to 'public' but send 'internal'
    from .reference.server import MockSubsystem

    strict = MockSubsystem(data_classification_max="public")
    with strict.client() as c:
        results = run_all_checks(c, strict.manifest())
        report = ConformanceReport.from_results(strict.manifest(), "mock://strict", results)
        # The default probe payload uses 'internal' classification, so the
        # reference subsystem should now reject the RPC round-trip itself —
        # confirming that classification enforcement is real.
        rpc_check = next(r for r in results if r.name == "rpc.roundtrip")
        # Note: this is the RPC check, not the ceiling check — the RPC check
        # sends 'internal'. It should fail because strict rejects it.
        assert not rpc_check.passed, (
            "expected strict subsystem to reject 'internal' classification"
        )
