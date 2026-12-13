# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

from core import updater


def test_update_check_targets_this_apps_repository() -> None:
    assert updater._CFG.release_repo == "Mr-Aurevo-X/Slagbin-Linux"
    assert updater._CFG.asset_name == "io.github.mraurevox.slagbin.flatpak"
