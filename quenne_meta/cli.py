"""QUENNE-META CLI entrypoint."""
from __future__ import annotations

import argparse
import sys

from .registry import CapabilityRegistry
from .router import NoCapabilityError, TaskRouter


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="quenne-meta")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("serve", help="Run the META API server (v0.2+)")
    s.add_argument("--config", default="./config/meta.yaml")

    d = sub.add_parser("plan", help="Dry-run a plan against a manifest set")
    d.add_argument("--manifest", action="append", required=True)
    d.add_argument("--capability", required=True)
    d.add_argument("--version", default=None)

    # --- conformance -----------------------------------------------------
    c = sub.add_parser(
        "conformance",
        help="Validate a subsystem against the Subsystem Contract (QM-TS-001 §16.4)",
    )
    c.add_argument("--manifest", required=True)
    c.add_argument("--endpoint", required=True)
    c.add_argument("--capability", default=None)
    c.add_argument("--sample-payload", default=None)
    c.add_argument("--out", default="./reports")
    c.add_argument("--insecure", action="store_true")
    c.add_argument("--ca-bundle", default=None)
    c.add_argument("--client-cert", nargs=2, metavar=("CERT", "KEY"), default=None)
    c.add_argument("--sign-key-file", default=None)
    c.add_argument("--timeout", type=float, default=10.0)
    c.add_argument("--json", action="store_true")

    args = p.parse_args(argv)

    if args.cmd == "plan":
        reg = CapabilityRegistry.from_manifest_files(args.manifest)
        router = TaskRouter(reg)
        try:
            plan = router.plan(
                {"capability": args.capability, "version": args.version},
                trace_id="0" * 32,
            )
        except NoCapabilityError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(plan)
        return 0

    if args.cmd == "serve":
        print("serve: not implemented in v0.1 (see spec §8.2)")
        return 0

    if args.cmd == "conformance":
        from tests.conformance.runner import main as conf_main

        argv2: list[str] = ["--manifest", args.manifest, "--endpoint", args.endpoint]
        if args.capability:     argv2 += ["--capability", args.capability]
        if args.sample_payload: argv2 += ["--sample-payload", args.sample_payload]
        argv2 += ["--out", args.out, "--timeout", str(args.timeout)]
        if args.insecure:       argv2.append("--insecure")
        if args.ca_bundle:      argv2 += ["--ca-bundle", args.ca_bundle]
        if args.client_cert:    argv2 += ["--client-cert", *args.client_cert]
        if args.sign_key_file:  argv2 += ["--sign-key-file", args.sign_key_file]
        if args.json:           argv2.append("--json")
        return conf_main(argv2)

    return 1
