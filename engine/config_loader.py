"""Configuration loading helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from engine.models import LeagueConfig, ModelConfig


def load_models_config(path: str | Path) -> tuple[dict[str, Any], list[ModelConfig]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    gateway = data.get("gateway", {})
    models = [ModelConfig(**item) for item in data["models"]]
    return gateway, models


def load_leagues_config(path: str | Path) -> tuple[dict[str, Any], list[LeagueConfig]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    leagues = [LeagueConfig(**item) for item in data["leagues"]]
    return data, leagues
