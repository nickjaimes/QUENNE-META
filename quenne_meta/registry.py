"""Capability Registry (QM-TS-001 §8.1).

Loads subsystem manifests, indexes their capabilities, and answers the
router's question: who can do this, at what version?
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

import yaml


class RegisteredCapability:
    """One capability offered by one subsystem."""

    def __init__(self, manifest: dict, capability: dict):
        self.manifest = manifest
        self.capability = capability

    @property
    def subsystem_name(self) -> str:
        return self.manifest["name"]

    @property
    def subsystem_version(self) -> str:
        return self.manifest["version"]

    @property
    def subsystem_ref(self) -> str:
        """The `name@version` reference used in plans (schemas/plan.json)."""
        return f"{self.subsystem_name}@{self.subsystem_version}"

    @property
    def capability_id(self) -> str:
        return self.capability["id"]

    @property
    def capability_version(self) -> str:
        return self.capability["version"]


def _version_matches(declared: str, requested: Optional[str]) -> bool:
    """Declared versions look like '1.x' or '1.2'; requested like '1', '1.2', '1.x'."""
    if not requested:
        return True
    d = declared.split(".")
    r = requested.split(".")
    for i, part in enumerate(r):
        if part in ("x", "*"):
            continue
        if i >= len(d) or (d[i] != "x" and d[i] != part):
            return False
    return True


class CapabilityRegistry:
    """An index of every capability offered by every registered subsystem."""

    def __init__(self, manifests: Optional[list[dict]] = None):
        self._manifests: list[dict] = []
        self._by_capability: dict[str, list[RegisteredCapability]] = {}
        for m in manifests or []:
            self.register(m)

    # -- loading ---------------------------------------------------------

    @classmethod
    def from_manifest_files(cls, paths: list[str]) -> "CapabilityRegistry":
        reg = cls()
        for p in paths:
            reg.register_file(p)
        return reg

    def register_file(self, path: str) -> dict:
        text = Path(path).read_text(encoding="utf-8")
        if path.endswith((".yaml", ".yml")):
            manifest = yaml.safe_load(text)
        else:
            manifest = json.loads(text)
        self.register(manifest)
        return manifest

    # -- registration ----------------------------------------------------

    def register(self, manifest: dict) -> None:
        for key in ("name", "version", "capabilities"):
            if key not in manifest:
                raise ValueError(f"manifest missing required field: {key}")
        self._manifests.append(manifest)
        for cap in manifest["capabilities"]:
            entry = RegisteredCapability(manifest, cap)
            self._by_capability.setdefault(cap["id"], []).append(entry)

    # -- queries ---------------------------------------------------------

    def manifests(self) -> list[dict]:
        return list(self._manifests)

    def capabilities(self) -> list[str]:
        return sorted(self._by_capability)

    def find(
        self, capability: str, version: Optional[str] = None
    ) -> Optional[RegisteredCapability]:
        """Best match for a capability: first registered whose version fits."""
        for entry in self._by_capability.get(capability, []):
            if _version_matches(entry.capability_version, version):
                return entry
        return None

    def find_all(self, capability: str) -> list[RegisteredCapability]:
        return list(self._by_capability.get(capability, []))

    def __len__(self) -> int:
        return len(self._manifests)
