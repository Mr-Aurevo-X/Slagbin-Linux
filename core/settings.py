# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations
from copy import deepcopy
from typing import Any
from core.paths import settings_path
from suite_common.settings import load_settings as _load, save_settings as _save

DEFAULTS: dict[str, Any] = {
    "language": "fr",
    "language_chosen": False,
    "last_page": "main",
}


def load_settings() -> dict[str, Any]:
    return _load(settings_path(), DEFAULTS)


def save_settings(settings: dict[str, Any]) -> None:
    _save(settings_path(), settings)


def needs_language_prompt(settings: dict[str, Any]) -> bool:
    return not bool(settings.get("language_chosen"))
