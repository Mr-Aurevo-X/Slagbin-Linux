# SPDX-License-Identifier: GPL-3.0-or-later
"""The version is the same everywhere it appears."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_version_is_consistent() -> None:
    version = (ROOT / "VERSION").read_text().strip()
    from ui_kit import chrome_config

    assert chrome_config.APP_VERSION == version
    meta = (ROOT / "packaging/flatpak/io.github.mraurevox.slagbin.metainfo.xml").read_text()
    assert re.search(r'<release version="([^"]+)"', meta).group(1) == version
    assert (ROOT / "packaging/RELEASE_NOTES.md").read_text().splitlines()[0].endswith(" " + version)
    assert f"## {version} " in (ROOT / "CHANGELOG.md").read_text()


def test_window_title_is_name_and_version() -> None:
    src = (ROOT / "suite_common/window_base.py").read_text(encoding="utf-8")
    assert 'title=f"{updater.app_display_name()} {updater.local_version()}"' in src
