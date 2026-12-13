# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared settings helpers."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


def load_settings(path: Path, defaults: dict[str, Any]) -> dict[str, Any]:
    if not path.is_file():
        return deepcopy(defaults)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return deepcopy(defaults)
    merged = deepcopy(defaults)
    if isinstance(data, dict):
        merged.update(data)
    return merged


def save_settings(path: Path, settings: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
