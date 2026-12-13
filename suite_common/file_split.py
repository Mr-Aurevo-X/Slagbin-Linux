# SPDX-License-Identifier: GPL-3.0-or-later
"""Split and join large files."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

DEFAULT_CHUNK = 1024 * 1024 * 1024  # 1 GiB


def split_file(source: Path, destination: Path, chunk_size: int = DEFAULT_CHUNK) -> list[Path]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    destination.mkdir(parents=True, exist_ok=True)
    parts: list[Path] = []
    index = 0
    buffer = 8 * 1024 * 1024
    with source.open("rb") as handle:
        while True:
            first = handle.read(min(buffer, chunk_size))
            if not first:
                break
            part = destination / f"{source.name}.part{index:03d}"
            with part.open("wb") as out:
                out.write(first)
                remaining = chunk_size - len(first)
                while remaining > 0:
                    data = handle.read(min(buffer, remaining))
                    if not data:
                        break
                    out.write(data)
                    remaining -= len(data)
            parts.append(part)
            index += 1
    return parts


_PART_RE = re.compile(r"\.part(\d+)$")


def _part_index(part: Path) -> int:
    match = _PART_RE.search(part.name)
    if match is None:
        raise ValueError(f"Not a split part: {part.name}")
    return int(match.group(1))


def join_files(parts: list[Path], destination: Path) -> None:
    ordered = sorted(parts, key=_part_index)  # numeric: part1000 after part999
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as out:
        for part in ordered:
            with part.open("rb") as src:
                shutil.copyfileobj(src, out, 8 * 1024 * 1024)
