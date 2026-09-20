# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import shutil
from pathlib import Path

from suite_common.steam_library import shader_cache_dirs


def list_cache_entries() -> list[tuple[str, Path, int]]:
    return shader_cache_dirs()


def delete_cache(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(str(path))
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()
