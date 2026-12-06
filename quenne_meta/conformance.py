"""Public re-export of the conformance suite so users can run it programmatically.

    from quenne_meta.conformance import run_all_checks, ConformanceReport
"""
from tests.conformance import (  # noqa: F401
    CheckResult,
    ConformanceReport,
    run_all_checks,
    check_manifest_schema,
    check_health,
    check_metrics,
    check_rpc_roundtrip,
    check_trace_propagation,
    check_trace_echo,
    check_idempotency,
    check_cancel,
    check_classification_ceiling,
)

__all__ = [
    "CheckResult",
    "ConformanceReport",
    "run_all_checks",
    "check_manifest_schema",
    "check_health",
    "check_metrics",
    "check_rpc_roundtrip",
    "check_trace_propagation",
    "check_trace_echo",
    "check_idempotency",
    "check_cancel",
    "check_classification_ceiling",
]
