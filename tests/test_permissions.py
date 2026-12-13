# SPDX-License-Identifier: GPL-3.0-or-later
"""Flatpak write access to Steam / external drives, write checks and the confirmation before deleting."""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path

import pytest

from suite_common.write_access import WriteDeniedError, check_deletable, check_writable, is_write_denied

ROOT = Path(__file__).resolve().parents[1]
APP_ID = "io.github.mraurevox.slagbin"
MANIFEST = ROOT / "packaging" / "flatpak" / f"{APP_ID}.json"

WRITABLE = {
    "xdg-data/Steam",
    "~/.steam",
    "~/.var/app/com.valvesoftware.Steam/data/Steam",
    "~/.var/app/com.valvesoftware.Steam/.local/share/Steam",
    "/run/media",
}
READ_ONLY = {"/mnt:ro", "/media:ro"}


def _filesystems() -> list[str]:
    args = json.loads(MANIFEST.read_text())["finish-args"]
    return [a.split("=", 1)[1] for a in args if a.startswith("--filesystem=")]


def test_manifest_grants_write_to_steam_and_removable_drives() -> None:
    fs = _filesystems()
    for path in WRITABLE:
        assert path in fs, path
        assert f"{path}:ro" not in fs, path


def test_manifest_keeps_the_rest_minimal() -> None:
    fs = _filesystems()
    assert READ_ONLY <= set(fs)
    for broad in ("host", "host-os", "host-etc", "/", "~/.var/app"):
        assert broad not in fs and f"{broad}:ro" not in fs and f"{broad}:rw" not in fs
    expected = {"home", "xdg-config/Mr-Aurevo-X:create"} | WRITABLE | READ_ONLY
    assert set(fs) == expected, set(fs) ^ expected


def _readonly_dir(path: Path) -> Path:
    path.mkdir(parents=True)
    path.chmod(0o555)
    return path


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores directory permissions")
def test_write_checks(tmp_path: Path) -> None:
    ok = tmp_path / "ok"
    ok.mkdir()
    check_writable(ok)
    check_writable(ok / "missing" / "child")  # nearest existing parent is writable
    locked = _readonly_dir(tmp_path / "locked")
    try:
        with pytest.raises(WriteDeniedError) as err:
            check_writable(locked / "new")
        assert is_write_denied(err.value) and err.value.filename == str(locked / "new")
    finally:
        locked.chmod(0o755)


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores directory permissions")
def test_delete_refused_on_read_only_parent_deletes_nothing(tmp_path: Path) -> None:
    from core.cache_cleaner import delete_cache, describe_error

    steamapps = tmp_path / "steamapps"
    cache = steamapps / "shadercache" / "570"
    cache.mkdir(parents=True)
    (cache / "blob.bin").write_bytes(b"x" * 10)
    (steamapps / "shadercache").chmod(0o555)
    try:
        with pytest.raises(WriteDeniedError) as err:
            delete_cache(cache, [steamapps])
        assert (cache / "blob.bin").exists()
        message = describe_error(err.value)
        assert "Rien n'a été supprimé" in message and str(cache.parent) in message
    finally:
        (steamapps / "shadercache").chmod(0o755)
    delete_cache(cache, [steamapps])  # writable again → deleted, no error
    assert not cache.exists()
    check_deletable(steamapps / "shadercache")


def test_other_errors_keep_the_generic_wording() -> None:
    from core.cache_cleaner import describe_error

    assert describe_error(FileNotFoundError("gone")).startswith("Erreur : ")


# --- confirmation before every deletion ------------------------------------------------
DELETERS = {"delete_cache", "delete_orphan", "rmtree", "unlink", "rmdir"}


def _calls(tree: ast.AST) -> list[ast.Call]:
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call)]


def _name(call: ast.Call) -> str:
    f = call.func
    return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")


@pytest.mark.parametrize("page", ["clean_page.py", "orphans_page.py"])
def test_ui_deletes_only_from_the_confirm_callback(page: str) -> None:
    tree = ast.parse((ROOT / "ui" / "pages" / page).read_text())
    methods = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    # 1. deletion calls live only in _delete
    for name, fn in methods.items():
        deleting = {_name(c) for c in _calls(fn)} & DELETERS
        if name not in {"_delete", "work"}:
            assert not deleting, f"{page}:{name} deletes without confirmation"
    assert {_name(c) for c in _calls(methods["_delete"])} & DELETERS
    # 2. _delete is only reached through confirm_destructive(..., on_confirm=lambda: self._delete(...))
    refs = [c for c in _calls(tree) if _name(c) == "_delete"]
    assert refs
    confirms = [c for c in _calls(methods["_confirm_delete"]) if _name(c) == "confirm_destructive"]
    assert len(confirms) == 1
    in_confirm = {id(c) for c in _calls(confirms[0])}
    assert all(id(r) in in_confirm for r in refs)
    # 3. the delete buttons open the confirmation, never _delete directly
    connects = [c for c in _calls(tree) if _name(c) == "connect" and len(c.args) >= 2]
    targets = {c.args[1].attr for c in connects if isinstance(c.args[1], ast.Attribute)}
    assert "_confirm_delete" in targets and "_delete" not in targets


@pytest.mark.parametrize("module,cls", [("clean_page", "CleanPage"), ("orphans_page", "OrphansPage")])
def test_delete_runs_only_after_confirm(module: str, cls: str, monkeypatch: pytest.MonkeyPatch) -> None:
    gi = pytest.importorskip("gi")
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    import importlib

    mod = importlib.import_module(f"ui.pages.{module}")
    asked: list = []
    monkeypatch.setattr(mod, "confirm_destructive", lambda *a, **k: asked.append(a))
    page = getattr(mod, cls).__new__(getattr(mod, cls))
    page._window = None
    deleted: list = []
    page._delete = lambda btn, path: deleted.append(path)  # type: ignore[method-assign]

    page._confirm_delete(None, Path("/x/steamapps/shadercache/570"), 1024)
    assert len(asked) == 1 and deleted == []  # dialog shown, nothing deleted yet
    asked[0][4]()  # user clicks "Delete"
    assert deleted == [Path("/x/steamapps/shadercache/570")]


MOUNTINFO = """\
1 0 0:30 / / rw,nosuid - tmpfs tmpfs rw,uid=1000
2 1 0:40 /home /home/u rw - btrfs /dev/sda2 rw
3 2 0:41 / /home/u/.var/app rw - tmpfs tmpfs rw
4 3 0:40 /home/.var/app/x /home/u/.var/app/x rw - btrfs /dev/sda2 rw
5 1 0:42 / /run/media/u/My\\040Disk rw - ntfs3 /dev/sdb1 rw
"""


def test_mount_type_lookup() -> None:
    from suite_common.write_access import _fs_type

    assert _fs_type(Path("/media/nothing"), MOUNTINFO) == "tmpfs"
    assert _fs_type(Path("/home/u/.local/share/Steam"), MOUNTINFO) == "btrfs"
    assert _fs_type(Path("/home/u/.var/app/other"), MOUNTINFO) == "tmpfs"
    assert _fs_type(Path("/home/u/.var/app/x/data"), MOUNTINFO) == "btrfs"
    assert _fs_type(Path("/run/media/u/My Disk/Saves"), MOUNTINFO) == "ntfs3"


def test_sandbox_tmpfs_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A folder the manifest does not expose lands on the sandbox tmpfs: writes would vanish."""
    from suite_common import write_access

    monkeypatch.setattr(write_access, "_in_sandbox", lambda: True)
    monkeypatch.setattr(write_access, "_fs_type", lambda p, m=None: "tmpfs")
    with pytest.raises(WriteDeniedError):
        check_writable(tmp_path / "not-exposed")
    monkeypatch.setattr(write_access, "_fs_type", lambda p, m=None: "btrfs")
    check_writable(tmp_path / "exposed")
