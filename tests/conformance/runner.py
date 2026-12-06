"""Programmatic / CLI runner for the conformance suite.

Usage:
    python -m tests.conformance.runner \
        --manifest ./manifests/example-quenne-llm.yaml \
        --endpoint https://quenne-llm.internal:443 \
        [--insecure] [--out ./reports] [--sign-key-file ./key.bin]
"""
from __future__ import annotations

import argparse
import json
import ssl
import sys
from pathlib import Path

import httpx
import yaml

from . import run_all_checks
from .report import ConformanceReport


def _load_manifest(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _build_client(
    endpoint: str,
    *,
    insecure: bool,
    ca_bundle: str | None,
    client_cert: tuple[str, str] | None,
    timeout: float,
) -> httpx.Client:
    """Build an httpx.Client with optional mTLS + CA bundle.

    - `insecure=True` disables verification (development only).
    - Otherwise, if `ca_bundle` is provided, it is used as the trust anchor.
    - If `client_cert` is provided, mTLS is enabled.
    """
    verify: bool | ssl.SSLContext
    if insecure:
        verify = False
    elif ca_bundle:
        verify = ssl.create_default_context(cafile=ca_bundle)
    else:
        verify = True

    cert = client_cert  # httpx accepts (cert, key) or cert only
    return httpx.Client(verify=verify, cert=cert, timeout=timeout)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="quenne-meta-conformance")
    p.add_argument("--manifest", required=True, type=Path)
    p.add_argument("--endpoint", required=True, help="base URL of the subsystem")
    p.add_argument("--capability", default=None)
    p.add_argument("--sample-payload", default=None,
                   help="JSON string; defaults to {\"echo\":\"conformance-test\"}")
    p.add_argument("--out", default="./reports", type=Path)
    p.add_argument("--insecure", action="store_true",
                   help="skip TLS verification (development only)")
    p.add_argument("--ca-bundle", default=None)
    p.add_argument("--client-cert", nargs=2, metavar=("CERT", "KEY"), default=None)
    p.add_argument("--sign-key-file", default=None, type=Path,
                   help="file containing a signing key (bytes)")
    p.add_argument("--timeout", type=float, default=10.0)
    p.add_argument("--json", action="store_true",
                   help="emit report JSON to stdout (in addition to files)")
    args = p.parse_args(argv)

    try:
        manifest = _load_manifest(args.manifest)
    except Exception as exc:
        print(f"error: failed to load manifest: {exc}", file=sys.stderr)
        return 2

    sample_payload = (
        json.loads(args.sample_payload) if args.sample_payload
        else {"echo": "conformance-test"}
    )

    client = _build_client(
        args.endpoint,
        insecure=args.insecure,
        ca_bundle=args.ca_bundle,
        client_cert=tuple(args.client_cert) if args.client_cert else None,
        timeout=args.timeout,
    )

    print(f"Running conformance checks against {args.endpoint} …")
    results = run_all_checks(
        client,
        manifest,
        capability=args.capability,
        sample_payload=sample_payload,
    )

    signing_key = None
    if args.sign_key_file:
        signing_key = args.sign_key_file.read_bytes()

    report = ConformanceReport.from_results(
        manifest, args.endpoint, results, signing_key=signing_key
    )
    json_path, md_path = report.write(args.out)

    for r in results:
        mark = "✅" if r.passed else "❌"
        print(f"  {mark} {r.name:<28} {r.duration_ms:>6.1f} ms  {r.message}")

    print()
    print(f"Result: {'PASS' if report.passed else 'FAIL'} "
          f"({report.summary['passed']}/{report.summary['total']} checks)")
    print(f"Reports: {json_path}")
    print(f"         {md_path}")

    if args.json:
        print()
        print(report.to_json())

    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
