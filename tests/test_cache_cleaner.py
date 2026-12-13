# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

from pathlib import Path

import pytest

from core.cache_cleaner import UnsafeDeletionError, delete_cache, delete_orphan, list_cache_entries
from suite_common.steam_library import list_orphan_compatdata


def _fake_steam(home: Path) -> Path:
    steamapps = home / ".local" / "share" / "Steam" / "steamapps"
    (steamapps / "shadercache" / "123" / "fozpipelinesv6").mkdir(parents=True)
    (steamapps / "shadercache" / "123" / "fozpipelinesv6" / "blob").write_bytes(b"x" * 100)
    (steamapps / "common" / "Game").mkdir(parents=True)
    (steamapps / "appmanifest_123.acf").write_text(
        '"AppState"\n{\n\t"appid"\t\t"123"\n\t"name"\t\t"Game"\n\t"installdir"\t\t"Game"\n}\n'
    )
    save = steamapps / "compatdata" / "123" / "pfx" / "drive_c" / "users" / "steamuser" / "save.dat"
    save.parent.mkdir(parents=True)
    save.write_text("precious")
    (steamapps / "compatdata" / "123" / "shadercache").mkdir()
    (steamapps / "compatdata" / "456" / "pfx").mkdir(parents=True)  # uninstalled game
    (steamapps / "compatdata" / "3000000000" / "pfx").mkdir(parents=True)  # non-Steam shortcut
    (steamapps / "compatdata" / "0" / "pfx").mkdir(parents=True)
    return steamapps


def test_cache_list_never_includes_wine_prefix(isolated_home: Path) -> None:
    steamapps = _fake_steam(isolated_home)
    paths = {p for _, p, _ in list_cache_entries()}
    assert steamapps.resolve() / "shadercache" / "123" in paths
    assert steamapps.resolve() / "compatdata" / "123" / "shadercache" in paths
    assert not any("pfx" in p.parts for p in paths)


def test_delete_cache_removes_shader_cache(isolated_home: Path) -> None:
    steamapps = _fake_steam(isolated_home)
    target = steamapps / "shadercache" / "123"
    delete_cache(target)
    assert not target.exists()
    assert (steamapps / "compatdata" / "123" / "pfx" / "drive_c" / "users" / "steamuser" / "save.dat").exists()


@pytest.mark.parametrize(
    "relative",
    [
        "compatdata/123/pfx/drive_c/users",
        "compatdata/123",
        "common/Game",
        "shadercache",
        ".",
    ],
)
def test_delete_cache_refuses_non_cache_paths(isolated_home: Path, relative: str) -> None:
    steamapps = _fake_steam(isolated_home)
    target = (steamapps / relative).resolve()
    with pytest.raises(UnsafeDeletionError):
        delete_cache(target)
    assert target.exists()


def test_delete_cache_refuses_outside_steam(isolated_home: Path, tmp_path: Path) -> None:
    _fake_steam(isolated_home)
    outside = tmp_path / "shadercache" / "999"
    outside.mkdir(parents=True)
    with pytest.raises(UnsafeDeletionError):
        delete_cache(outside)
    assert outside.exists()


def test_delete_cache_refuses_symlink_escape(isolated_home: Path, tmp_path: Path) -> None:
    steamapps = _fake_steam(isolated_home)
    victim = tmp_path / "victim"
    victim.mkdir()
    (victim / "keep.txt").write_text("keep")
    link = steamapps / "shadercache" / "777"
    link.symlink_to(victim, target_is_directory=True)
    with pytest.raises(UnsafeDeletionError):
        delete_cache(link)
    assert (victim / "keep.txt").exists()


def test_orphans_skip_installed_non_steam_and_default_prefix(isolated_home: Path) -> None:
    _fake_steam(isolated_home)
    names = {p.name for _, p, _ in list_orphan_compatdata()}
    assert names == {"456"}


def test_delete_orphan_only_uninstalled_steam_ids(isolated_home: Path) -> None:
    steamapps = _fake_steam(isolated_home)
    for app_id in ("123", "3000000000", "0"):
        with pytest.raises(UnsafeDeletionError):
            delete_orphan(steamapps / "compatdata" / app_id)
        assert (steamapps / "compatdata" / app_id).exists()
    delete_orphan(steamapps / "compatdata" / "456")
    assert not (steamapps / "compatdata" / "456").exists()


def test_delete_missing_path_raises(isolated_home: Path) -> None:
    steamapps = _fake_steam(isolated_home)
    with pytest.raises(FileNotFoundError):
        delete_cache(steamapps / "shadercache" / "999")
