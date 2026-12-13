# SPDX-License-Identifier: GPL-3.0-or-later
"""Run with: python3 -m pytest apps/<app>/tests (one app per pytest process: every app has a `core` package)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[1]
INFRA = APP_DIR.parents[1] / "infra"
for entry in (str(APP_DIR), str(INFRA)):
    if entry not in sys.path:
        sys.path.insert(0, entry)


@pytest.fixture(autouse=True)
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Never touch the real ~/.config, ~/.local/share or Steam install."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / ".config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    return home
