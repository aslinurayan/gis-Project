"""
A very small model registry: every trained model is saved as
``models/model_<version>.joblib`` and listed in ``models/registry.json``.
``models/current.txt`` names the version the web app uses.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib

from . import config as C

REGISTRY_FILE = C.MODELS_DIR / "registry.json"
CURRENT_FILE = C.MODELS_DIR / "current.txt"


def _read() -> list[dict]:
    if REGISTRY_FILE.exists():
        return json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    return []


def list_versions() -> list[dict]:
    return _read()


def next_version() -> str:
    versions = _read()
    nums = [int(v["version"].lstrip("v")) for v in versions if v["version"].lstrip("v").isdigit()]
    return f"v{(max(nums) + 1) if nums else 1}"


def save(bundle, make_current: bool = True) -> Path:
    C.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    if not bundle.version or bundle.version == "v0":
        bundle.version = next_version()
    path = C.MODELS_DIR / f"model_{bundle.version}.joblib"
    joblib.dump(bundle, path, compress=3)
    entries = [e for e in _read() if e["version"] != bundle.version]
    entries.append({
        "version": bundle.version, "model": bundle.model_name, "trained_at": bundle.trained_at,
        "n_train": bundle.n_train, "data_mode": bundle.data_mode, "metrics": bundle.metrics,
        "params": {k: (v if isinstance(v, (int, float, str, bool, type(None))) else str(v))
                   for k, v in bundle.params.items()},
        "file": path.name, "notes": bundle.notes,
    })
    REGISTRY_FILE.write_text(json.dumps(entries, indent=2, default=str), encoding="utf-8")
    if make_current:
        set_current(bundle.version)
    return path


def set_current(version: str):
    CURRENT_FILE.write_text(version, encoding="utf-8")


def current_version() -> str | None:
    if CURRENT_FILE.exists():
        return CURRENT_FILE.read_text(encoding="utf-8").strip() or None
    versions = _read()
    return versions[-1]["version"] if versions else None


def load(version: str | None = None):
    version = version or current_version()
    if version is None:
        return None
    path = C.MODELS_DIR / f"model_{version}.joblib"
    return joblib.load(path) if path.exists() else None
