# SPDX-License-Identifier: GPL-3.0-or-later
"""The window saves its own changes without losing what another page wrote meanwhile."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("gi")

from core import settings as app_settings
from suite_common.window_base import BaseMainWindow


def _window() -> SimpleNamespace:
    window = SimpleNamespace(_settings=app_settings.load_settings())
    window._persist = lambda **changes: BaseMainWindow._persist(window, **changes)
    return window


def _page_writes_a_setting() -> None:
    data = app_settings.load_settings()
    data["custom_targets"] = [{"id": "custom-saves"}]
    app_settings.save_settings(data)


def test_changing_page_keeps_settings_written_by_a_page() -> None:
    window = _window()
    _page_writes_a_setting()
    window._persist(last_page="versions")
    saved = app_settings.load_settings()
    assert saved["last_page"] == "versions"
    assert saved["custom_targets"] == [{"id": "custom-saves"}]


def test_preferences_keep_settings_written_by_a_page() -> None:
    window = _window()
    snapshot = {**window._settings, "custom_targets": [], "check_updates_on_start": True}
    window._settings["custom_targets"] = []
    _page_writes_a_setting()
    BaseMainWindow._save_prefs(window, snapshot)
    saved = app_settings.load_settings()
    assert saved["check_updates_on_start"] is True
    assert saved["custom_targets"] == [{"id": "custom-saves"}]
