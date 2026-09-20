# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations
import os
from pathlib import Path

APP_SLUG = "slagbin"
FLATPAK_ID = "io.github.mraurevox.slagbin"


def config_dir() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    path = base / "Mr-Aurevo-X" / "linux-flatpak-suite" / APP_SLUG
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_path() -> Path:
    return config_dir() / "settings.json"
