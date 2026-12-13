# SPDX-License-Identifier: GPL-3.0-or-later
"""localconfig.vdf read/write used by Primer (launch options) and Deckweave (playtime)."""

from __future__ import annotations

from pathlib import Path

import pytest

from suite_common import steam_library as sl

LOCALCONFIG = """"UserLocalConfigStore"
{
\t"apptickets"
\t{
\t\t"620"\t\t"ticket-data"
\t}
\t"Software"
\t{
\t\t"Valve"
\t\t{
\t\t\t"Steam"
\t\t\t{
\t\t\t\t"apps"
\t\t\t\t{
\t\t\t\t\t"620"
\t\t\t\t\t{
\t\t\t\t\t\t"LastPlayed"\t\t"1700000000"
\t\t\t\t\t\t"Playtime"\t\t"125"
\t\t\t\t\t}
\t\t\t\t\t"570"
\t\t\t\t\t{
\t\t\t\t\t\t"LaunchOptions"\t\t"-novid"
\t\t\t\t\t\t"cloud"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"LaunchOptions"\t\t"nested-not-me"
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t}
}
"""


@pytest.fixture()
def steam_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    steam = home / ".local" / "share" / "Steam"
    (steam / "steamapps").mkdir(parents=True)
    cfg = steam / "userdata" / "111" / "config" / "localconfig.vdf"
    cfg.parent.mkdir(parents=True)
    cfg.write_text(LOCALCONFIG)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(sl, "steam_is_running", lambda: False)
    return cfg


def _reparse(cfg: Path, app_id: str) -> str:
    return sl.get_steam_launch_options(app_id)


def test_read_is_scoped_to_apps_block(steam_home: Path) -> None:
    assert sl.get_steam_launch_options("570") == "-novid"
    assert sl.get_steam_launch_options("620") == ""


def test_insert_in_app_block_not_in_apptickets(steam_home: Path) -> None:
    sl.set_steam_launch_options("620", "gamemoderun %command%")
    text = steam_home.read_text()
    assert '"620"\t\t"ticket-data"' in text  # apptickets entry untouched
    assert sl.get_steam_launch_options("620") == "gamemoderun %command%"
    assert sl.playtime_minutes("620") == 125


def test_replace_only_direct_child(steam_home: Path) -> None:
    sl.set_steam_launch_options("570", "PROTON_LOG=1 %command%")
    text = steam_home.read_text()
    assert "nested-not-me" in text
    assert sl.get_steam_launch_options("570") == "PROTON_LOG=1 %command%"


@pytest.mark.parametrize(
    "options",
    [
        'WINEDLLOVERRIDES="dxgi=n,b" %command%',
        r"C:\games\x \g<0> \1 %command%",
        "",
    ],
)
def test_roundtrip_quotes_and_backslashes_twice(steam_home: Path, options: str) -> None:
    sl.set_steam_launch_options("570", options)
    sl.set_steam_launch_options("570", options)  # second write must not corrupt the file
    assert sl.get_steam_launch_options("570") == options
    assert sl.playtime_minutes("620") == 125
    assert steam_home.read_text().count("{") == steam_home.read_text().count("}")


def test_write_keeps_backup(steam_home: Path) -> None:
    sl.set_steam_launch_options("570", "-x")
    backups = list(steam_home.parent.glob("localconfig.vdf.bak-*"))
    assert len(backups) == 1 and backups[0].read_text() == LOCALCONFIG


def test_unknown_app_raises_and_leaves_file(steam_home: Path) -> None:
    with pytest.raises(ValueError):
        sl.set_steam_launch_options("999", "-x")
    assert steam_home.read_text() == LOCALCONFIG


def test_refuses_while_steam_runs(steam_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sl, "steam_is_running", lambda: True)
    with pytest.raises(RuntimeError):
        sl.set_steam_launch_options("570", "-x")
    assert steam_home.read_text() == LOCALCONFIG


def test_playtime_reads_localconfig(steam_home: Path) -> None:
    assert sl.playtime_minutes("620") == 125
    assert sl.playtime_minutes("570") is None
