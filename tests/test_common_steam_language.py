# SPDX-License-Identifier: GPL-3.0-or-later
"""The Steam status banner follows the interface language."""

from __future__ import annotations

from pathlib import Path

import pytest

from suite_common import i18n_base
from suite_common.steam_library import SteamDiscovery


@pytest.fixture(autouse=True)
def _restore_language():
    before = i18n_base.language()
    yield
    i18n_base.set_language(before)


def _summary(lang: str, discovery: SteamDiscovery) -> str:
    i18n_base.set_language(lang)
    return "\n".join(discovery.summary_lines())


def test_steam_missing() -> None:
    missing = SteamDiscovery(None, (), (), 0)
    assert _summary("fr", missing).startswith("Steam introuvable.\nDossiers vérifiés")
    assert _summary("en", missing).startswith("Steam not found.\nChecked")


def test_steam_found_with_a_missing_library() -> None:
    root, extra = Path("/games/Steam"), Path("/mnt/ssd")
    found = SteamDiscovery(root, (root,), (root, extra), 12)
    french = _summary("fr", found)
    assert "Dossier Steam : /games/Steam" in french
    assert "Jeux listés : 12" in french
    assert "[indisponible] /mnt/ssd" in french
    assert "Astuce" in french
    english = _summary("en", found)
    assert "Steam root: /games/Steam" in english
    assert "[unavailable] /mnt/ssd" in english
    assert "Tip" in english
