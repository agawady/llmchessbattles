"""Configuration loading helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from engine.models import LeagueConfig, ModelConfig

DEFAULT_PROFILES_DIR = Path(__file__).resolve().parent.parent / "config" / "profiles"


def load_models_config(path: str | Path) -> tuple[dict[str, Any], list[ModelConfig]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    gateway = data.get("gateway", {})
    models = [ModelConfig(**item) for item in data["models"]]
    return gateway, models


def load_leagues_config(path: str | Path) -> tuple[dict[str, Any], list[LeagueConfig]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    leagues = [LeagueConfig(**item) for item in data["leagues"]]
    return data, leagues


def list_profiles(profiles_dir: Optional[str | Path] = None) -> list[str]:
    """Return sorted profile names discovered dynamically from config/profiles/*.json."""
    target_dir = Path(profiles_dir) if profiles_dir is not None else DEFAULT_PROFILES_DIR
    if not target_dir.exists():
        return []
    return sorted(p.stem for p in target_dir.glob("*.json"))


def load_profile(
    profile_name_or_path: str | Path,
    profiles_dir: Optional[str | Path] = None,
) -> dict[str, Any]:
    """Dynamically load a tournament mode/profile by name (from config/profiles/) or path."""
    raw_ref = str(profile_name_or_path).strip()
    candidate = Path(raw_ref)
    if candidate.exists() and candidate.is_file():
        return json.loads(candidate.read_text(encoding="utf-8"))

    target_dir = Path(profiles_dir) if profiles_dir is not None else DEFAULT_PROFILES_DIR
    stem = raw_ref[:-5] if raw_ref.endswith(".json") else raw_ref
    by_name = target_dir / f"{stem}.json"
    if not by_name.exists():
        avail = list_profiles(target_dir)
        raise FileNotFoundError(
            f"Unknown tournament profile '{profile_name_or_path}'. "
            f"Available profiles in {target_dir}: {', '.join(avail) or '(none)'}"
        )
    return json.loads(by_name.read_text(encoding="utf-8"))


def merge_model_overrides(
    base_overrides: dict[str, dict[str, Any]],
    profile_overrides: Optional[dict[str, dict[str, Any]]],
) -> dict[str, dict[str, Any]]:
    """Deep-merge per-model profile overrides on top of base config/model_overrides.json."""
    merged: dict[str, dict[str, Any]] = {
        mid: dict(cfg) for mid, cfg in (base_overrides or {}).items()
    }
    for mid, patch in (profile_overrides or {}).items():
        if not isinstance(patch, dict):
            continue
        cur = dict(merged.get(mid, {}))
        cur.update(patch)
        merged[mid] = cur
    return merged
