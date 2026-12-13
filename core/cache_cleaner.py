# SPDX-License-Identifier: GPL-3.0-or-later
"""Delete Steam shader caches and orphan Proton prefixes — only inside known Steam layouts."""

from __future__ import annotations

import shutil
from collections.abc import Iterable
from pathlib import Path

from suite_common.steam_library import (
    NON_STEAM_APPID_MIN,
    installed_app_ids,
    iter_steamapps_dirs,
    shader_cache_dirs,
)
from suite_common.write_access import check_deletable


class UnsafeDeletionError(ValueError):
    """Raised when a path is not a cache/orphan folder Slagbin is allowed to delete."""


def describe_error(exc: BaseException) -> str:
    """User-facing text for a failed deletion (clear wording when writing is refused)."""
    from core import i18n
    from suite_common.write_access import denied_path, is_write_denied

    if is_write_denied(exc):
        return i18n.t("write_denied", path=denied_path(exc))
    return i18n.t("error", message=str(exc))


def list_cache_entries() -> list[tuple[str, Path, int]]:
    return shader_cache_dirs()


def _relative_parts(path: Path, steamapps_dirs: Iterable[Path]) -> tuple[str, ...] | None:
    resolved = path.resolve(strict=True)
    for steamapps in steamapps_dirs:
        try:
            return resolved.relative_to(steamapps.resolve()).parts
        except ValueError:
            continue
    return None


def classify(path: Path, steamapps_dirs: Iterable[Path] | None = None) -> str | None:
    """Return "shader", "compat_shader" or "compatdata" for deletable layouts, else None."""
    if path.is_symlink() or not path.is_dir():
        return None
    dirs = list(steamapps_dirs) if steamapps_dirs is not None else iter_steamapps_dirs()
    parts = _relative_parts(path, dirs)
    if parts is None:
        return None
    if len(parts) == 2 and parts[0] == "shadercache" and parts[1].isdigit():
        return "shader"
    if len(parts) == 3 and parts[0] == "compatdata" and parts[1].isdigit() and parts[2] == "shadercache":
        return "compat_shader"
    if len(parts) == 2 and parts[0] == "compatdata" and parts[1].isdigit():
        return "compatdata"
    return None


def delete_cache(path: Path, steamapps_dirs: Iterable[Path] | None = None) -> None:
    """Delete a shader cache folder (steamapps/shadercache/<id> or compatdata/<id>/shadercache)."""
    if not path.exists():
        raise FileNotFoundError(str(path))
    kind = classify(path, steamapps_dirs)
    if kind not in {"shader", "compat_shader"}:
        raise UnsafeDeletionError(f"Refused: not a Steam shader cache folder: {path}")
    check_deletable(path)  # read-only mount → clear error, nothing half-deleted
    shutil.rmtree(path)


def delete_orphan(
    path: Path,
    steamapps_dirs: Iterable[Path] | None = None,
    installed: set[str] | None = None,
) -> None:
    """Delete a Proton prefix whose AppID is no longer installed (never non-Steam shortcuts)."""
    if not path.exists():
        raise FileNotFoundError(str(path))
    kind = classify(path, steamapps_dirs)
    if kind != "compatdata":
        raise UnsafeDeletionError(f"Refused: not a Steam compatdata folder: {path}")
    app_id = path.name
    if int(app_id) == 0 or int(app_id) >= NON_STEAM_APPID_MIN:
        raise UnsafeDeletionError(f"Refused: AppID {app_id} is not a Steam store game")
    known = installed if installed is not None else installed_app_ids()
    if app_id in known:
        raise UnsafeDeletionError(f"Refused: AppID {app_id} is still installed")
    check_deletable(path)
    shutil.rmtree(path)
