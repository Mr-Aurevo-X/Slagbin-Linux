#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Inject monorepo infra path for local dev (Flatpak uses launcher script)."""

from __future__ import annotations

import sys
from pathlib import Path


def bootstrap_paths(app_root: Path) -> None:
    mono = app_root.parent.parent
    infra = mono / "infra"
    for entry in (str(app_root), str(infra)):
        if entry not in sys.path:
            sys.path.insert(0, entry)
