# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations
from pathlib import Path
from suite_common import updater as base

_CFG = base.ReleaseConfig(
    flatpak_id="io.github.mraurevox.slagbin",
    app_display_name="Slagbin",
    asset_name="io.github.mraurevox.slagbin.flatpak",
    version_file=Path(__file__).resolve().parents[1] / "VERSION",
    installed_version_path=Path("/app/share/slagbin/VERSION"),
    user_agent="Slagbin",
    release_repo="Mr-Aurevo-X/Slagbin-Linux",
)


def local_version() -> str:
    return base.local_version(_CFG)


def app_display_name() -> str:
    return _CFG.app_display_name


def check_for_update(*, raise_on_error: bool = False) -> dict | None:
    return base.check_for_update(_CFG, raise_on_error=raise_on_error)


def format_update_dialog_commands(info: dict) -> str:
    return base.format_update_dialog_commands(_CFG, info)


def format_update_dialog_body(info: dict) -> str:
    return base.format_update_dialog_body(_CFG, info)
