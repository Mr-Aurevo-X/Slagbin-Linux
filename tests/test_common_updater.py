# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import urllib.error
from pathlib import Path

import pytest

from suite_common import updater

ASSET = "io.github.mraurevox.forge.flatpak"
REPO = "Mr-Aurevo-X/Forge-Linux"


def _cfg(tmp_path: Path, version: str = "1.1.1") -> updater.ReleaseConfig:
    vfile = tmp_path / "VERSION"
    vfile.write_text(version)
    return updater.ReleaseConfig(
        flatpak_id="io.github.mraurevox.forge",
        app_display_name="Forge",
        asset_name=ASSET,
        version_file=vfile,
        installed_version_path=tmp_path / "missing",
        release_repo=REPO,
    )


def _release(tag: str, asset: str = ASSET, **extra: object) -> dict:
    return {
        "tag_name": tag,
        "html_url": f"https://github.com/{REPO}/releases/tag/{tag}",
        "assets": [{"name": asset, "browser_download_url": f"https://github.com/{REPO}/releases/download/{tag}/{asset}"}],
        **extra,
    }


def test_default_release_repo_is_overridden_per_app() -> None:
    assert updater.ReleaseConfig("a", "A", "a.flatpak", Path("v"), Path("w"), release_repo="x/y").release_repo == "x/y"


def test_picks_newest_release_carrying_this_apps_asset() -> None:
    data = [
        _release("crypto-tracker-v9.9.9", asset="org.mraurevox.CryptoTracker.flatpak"),
        _release("forge-v1.2.0"),
        _release("forge-v1.10.0"),
        _release("forge-v2.0.0", prerelease=True),
        _release("forge-v3.0.0", draft=True),
    ]
    info = updater.parse_latest_release(data, ASSET, REPO)
    assert info is not None
    assert info["version"] == "1.10.0" and info["tag"] == "forge-v1.10.0"


def test_ignores_non_github_download_urls() -> None:
    rel = _release("forge-v9.0.0")
    rel["assets"][0]["browser_download_url"] = "http://evil.example/forge.flatpak"
    assert updater.parse_latest_release([rel], ASSET, REPO) is None


def test_update_only_when_remote_is_newer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(updater, "_http_json", lambda url, ua, timeout=0: [_release("forge-v1.1.1")])
    assert updater.check_for_update(_cfg(tmp_path)) is None
    monkeypatch.setattr(updater, "_http_json", lambda url, ua, timeout=0: [_release("forge-v1.2.0")])
    info = updater.check_for_update(_cfg(tmp_path))
    assert info is not None and info["version"] == "1.2.0"
    commands = updater.format_update_dialog_commands(_cfg(tmp_path), info)
    assert "curl -fL -o io.github.mraurevox.forge.flatpak https://github.com/" in commands
    assert "gh " not in commands


def test_offline_is_silent_for_auto_and_explicit_for_manual(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(url: str, ua: str, timeout: float = 0) -> object:
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(updater, "_http_json", boom)
    assert updater.check_for_update(_cfg(tmp_path)) is None
    with pytest.raises(RuntimeError, match="offline"):
        updater.check_for_update(_cfg(tmp_path), raise_on_error=True)


def test_http_timeout_is_bounded() -> None:
    assert 0 < updater.HTTP_TIMEOUT <= 10


def test_each_app_can_target_its_own_release_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from dataclasses import replace

    seen: list[str] = []

    def record(url: str, ua: str, timeout: float = 0) -> object:
        seen.append(url)
        return []

    monkeypatch.setattr(updater, "_http_json", record)
    cfg = replace(_cfg(tmp_path), release_repo="Mr-Aurevo-X/Forge-Linux")
    assert updater.check_for_update(cfg) is None
    assert seen == ["https://api.github.com/repos/Mr-Aurevo-X/Forge-Linux/releases?per_page=100"]


def test_private_or_empty_repo_gives_a_clear_error_only_when_asked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from dataclasses import replace

    def not_found(url: str, ua: str, timeout: float = 0) -> object:
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    monkeypatch.setattr(updater, "_http_json", not_found)
    cfg = replace(_cfg(tmp_path), release_repo="Mr-Aurevo-X/Forge-Linux")
    assert updater.check_for_update(cfg) is None  # startup check: silent, never blocks
    with pytest.raises(updater.ReleasesUnavailable, match="Forge-Linux"):
        updater.check_for_update(cfg, raise_on_error=True)
