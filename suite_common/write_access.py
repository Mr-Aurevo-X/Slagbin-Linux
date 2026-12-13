# SPDX-License-Identifier: GPL-3.0-or-later
"""Check that a path can be written before a destructive or restoring action.

Inside the Flatpak, a folder the manifest mounts read-only (or does not expose) fails
with EROFS/EACCES. Checking first avoids a half-done deletion or restore and lets the
UI show a clear message instead of a raw OS error.
"""

from __future__ import annotations

import errno
import os
from pathlib import Path

_DENIED_ERRNOS = {errno.EROFS, errno.EACCES, errno.EPERM}


class WriteDeniedError(PermissionError):
    """The app may not write to this path (read-only mount or no permission)."""

    @property
    def read_only(self) -> bool:
        return self.errno == errno.EROFS


def _nearest_existing(path: Path) -> Path:
    current = path
    while not current.exists() and current != current.parent:
        current = current.parent
    return current


def _is_read_only_mount(path: Path) -> bool:
    try:
        return bool(os.statvfs(path).f_flag & os.ST_RDONLY)
    except OSError:
        return False


def _unescape_mount(field: str) -> str:
    return field.replace("\\040", " ").replace("\\011", "\t").replace("\\012", "\n").replace("\\134", "\\")


def _fs_type(path: Path, mountinfo: str | None = None) -> str | None:
    """Filesystem type of the mount holding `path` (longest mount point prefix in mountinfo)."""
    if mountinfo is None:
        try:
            mountinfo = Path("/proc/self/mountinfo").read_text()
        except OSError:
            return None
    target = os.path.realpath(path)
    best, best_type = "", None
    for line in mountinfo.splitlines():
        left, sep, right = line.partition(" - ")
        fields = left.split()
        if not sep or len(fields) < 5 or not right.split():
            continue
        point = _unescape_mount(fields[4])
        inside = target == point or target.startswith(point.rstrip("/") + "/")
        if inside and len(point) >= len(best):
            best, best_type = point, right.split()[0]
    return best_type


def _in_sandbox() -> bool:
    return Path("/.flatpak-info").exists()


def check_writable(path: Path) -> None:
    """Raise WriteDeniedError if `path` (or, if missing, its nearest existing parent) is not writable.

    In the Flatpak sandbox a folder the manifest does not expose either does not exist or
    sits on the sandbox's own tmpfs (`/`, `~/.var/app`…): writing there would "succeed" and
    vanish when the app closes, so it is refused like a read-only folder.
    """
    probe = _nearest_existing(Path(path))
    if os.access(probe, os.W_OK) and not (_in_sandbox() and _fs_type(probe) == "tmpfs"):
        return
    code = errno.EROFS if _is_read_only_mount(probe) else errno.EACCES
    raise WriteDeniedError(code, os.strerror(code), str(path))


def check_deletable(path: Path) -> None:
    """A folder can be removed only if both it and its parent are writable."""
    path = Path(path)
    check_writable(path.parent)
    check_writable(path)


def is_write_denied(exc: BaseException) -> bool:
    return isinstance(exc, OSError) and exc.errno in _DENIED_ERRNOS


def denied_path(exc: BaseException) -> str:
    return str(getattr(exc, "filename", "") or "")
