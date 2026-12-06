"""Conformance report generation (JSON + Markdown + optional HMAC signature)."""
from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .checks import CheckResult


@dataclass
class ConformanceReport:
    subsystem: str
    version: str
    endpoint: str
    checked_at: str
    checks: list[dict]
    passed: bool
    summary: dict = field(default_factory=dict)
    signature: Optional[str] = None

    @classmethod
    def from_results(
        cls,
        manifest: dict,
        endpoint: str,
        results: list[CheckResult],
        signing_key: Optional[bytes] = None,
    ) -> "ConformanceReport":
        passed = all(r.passed for r in results)
        report = cls(
            subsystem=manifest.get("name", "unknown"),
            version=manifest.get("version", "0.0.0"),
            endpoint=endpoint,
            checked_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            checks=[r.to_dict() for r in results],
            passed=passed,
            summary={
                "total": len(results),
                "passed": sum(1 for r in results if r.passed),
                "failed": sum(1 for r in results if not r.passed),
                "duration_ms_total": round(sum(r.duration_ms for r in results), 2),
            },
        )
        if signing_key:
            report.signature = report._sign(signing_key)
        return report

    def _canonical_bytes(self) -> bytes:
        d = asdict(self)
        d.pop("signature", None)
        return json.dumps(d, sort_keys=True, separators=(",", ":")).encode()

    def _sign(self, key: bytes) -> str:
        sig = hmac.new(key, self._canonical_bytes(), hashlib.sha256).hexdigest()
        return f"hmac-sha256:{sig}"

    def verify(self, key: bytes) -> bool:
        if not self.signature:
            return False
        expected = self._sign(key)
        return hmac.compare_digest(expected, self.signature)

    # -- outputs ---------------------------------------------------------

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(asdict(self), indent=indent)

    def to_markdown(self) -> str:
        status = "✅ PASS" if self.passed else "❌ FAIL"
        lines = [
            f"# Conformance Report — `{self.subsystem}@{self.version}`",
            "",
            f"**Status:** {status}  ",
            f"**Endpoint:** `{self.endpoint}`  ",
            f"**Checked at:** {self.checked_at}  ",
            f"**Checks:** {self.summary['passed']}/{self.summary['total']} passed "
            f"({self.summary['duration_ms_total']} ms total)",
            "",
            "| # | Check | Result | Message | Duration |",
            "|---|---|---|---|---|",
        ]
        for i, c in enumerate(self.checks, start=1):
            mark = "✅" if c["passed"] else "❌"
            msg = c["message"].replace("|", "\\|")
            lines.append(
                f"| {i} | `{c['name']}` | {mark} | {msg} | {c['duration_ms']:.1f} ms |"
            )

        failed = [c for c in self.checks if not c["passed"]]
        if failed:
            lines += ["", "## Failures", ""]
            for c in failed:
                lines.append(f"### ❌ `{c['name']}`")
                lines.append("")
                lines.append(f"**Message:** {c['message']}")
                if c.get("details"):
                    lines.append("")
                    lines.append("```json")
                    lines.append(json.dumps(c["details"], indent=2))
                    lines.append("```")
                lines.append("")

        if self.signature:
            lines += ["", f"**Signature:** `{self.signature}`", ""]

        return "\n".join(lines)

    def write(self, out_dir: Path) -> tuple[Path, Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = f"{self.subsystem}-{self.version}-{self.checked_at.replace(':', '')}"
        json_path = out_dir / f"{stem}.json"
        md_path = out_dir / f"{stem}.md"
        json_path.write_text(self.to_json(), encoding="utf-8")
        md_path.write_text(self.to_markdown(), encoding="utf-8")
        return json_path, md_path
