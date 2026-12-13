# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared Steam library discovery helpers."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

# Non-Steam shortcuts (Heroic, Lutris, emulators…) get 32-bit AppIDs with the high bit set.
NON_STEAM_APPID_MIN = 2**31


@dataclass(frozen=True)
class SteamGame:
    app_id: str
    name: str
    install_dir: Path | None
    compatdata_dir: Path | None


@dataclass(frozen=True)
class SteamDiscovery:
    root: Path | None
    accessible_libraries: tuple[Path, ...]
    configured_libraries: tuple[Path, ...]
    game_count: int

    def summary_lines(self) -> list[str]:
        if self.root is None:
            return [
                "Steam not found.",
                "Checked: ~/.local/share/Steam, ~/.steam/steam, Flatpak Steam.",
            ]
        lines = [f"Steam root: {self.root}"]
        lines.append(f"Games listed: {self.game_count}")
        lines.append(f"Libraries accessible: {len(self.accessible_libraries)}")
        configured = set(self.configured_libraries)
        accessible = set(self.accessible_libraries)
        for path in self.configured_libraries:
            marker = "OK" if path in accessible else "unavailable"
            lines.append(f"  [{marker}] {path}")
        missing = configured - accessible
        if missing:
            lines.append(
                "Tip: mount removable drives (/run/media, /mnt) before scanning."
            )
        return lines


def steam_root() -> Path | None:
    home = Path.home()
    candidates = (
        home / ".steam" / "steam",
        home / ".local" / "share" / "Steam",
        home / ".var" / "app" / "com.valvesoftware.Steam" / "data" / "Steam",
    )
    for path in candidates:
        if (path / "steamapps").is_dir():
            return path.resolve()
    return None


def steamapps_dir() -> Path | None:
    root = steam_root()
    if root is None:
        return None
    path = root / "steamapps"
    return path if path.is_dir() else None


def _parse_vdf_value(block: str, key: str) -> str | None:
    pattern = rf'"{re.escape(key)}"\s+"([^"]*)"'
    match = re.search(pattern, block)
    return match.group(1) if match else None


def _parse_appmanifest(path: Path) -> SteamGame | None:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    app_id = _parse_vdf_value(text, "appid")
    name = _parse_vdf_value(text, "name")
    install_dir = _parse_vdf_value(text, "installdir")
    if not app_id or not name:
        return None
    steamapps = path.parent
    common = steamapps / "common" / install_dir if install_dir else None
    compat = steamapps / "compatdata" / app_id
    return SteamGame(
        app_id=app_id,
        name=name,
        install_dir=common if common and common.is_dir() else None,
        compatdata_dir=compat if compat.is_dir() else None,
    )


def _libraryfolder_paths_from_vdf() -> list[Path]:
    steamapps = steamapps_dir()
    root = steam_root()
    if steamapps is None:
        return []
    lib_candidates: list[Path] = [steamapps / "libraryfolders.vdf"]
    if root is not None:
        lib_candidates.append(root / "config" / "libraryfolders.vdf")
    roots: list[Path] = []
    primary = steamapps.parent.resolve()
    roots.append(primary)
    for lib_vdf in lib_candidates:
        if not lib_vdf.is_file():
            continue
        try:
            text = lib_vdf.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for match in re.finditer(r'"path"\s+"([^"]+)"', text):
            path = Path(match.group(1).replace("\\\\", "/")).expanduser()
            try:
                resolved = path.resolve()
            except OSError:
                resolved = path
            if resolved not in roots:
                roots.append(resolved)
    return roots


def load_libraryfolders() -> list[Path]:
    accessible: list[Path] = []
    for path in _libraryfolder_paths_from_vdf():
        steam_path = path / "steamapps"
        if steam_path.is_dir():
            if path not in accessible:
                accessible.append(path)
    return accessible


def iter_steamapps_dirs() -> list[Path]:
    dirs: list[Path] = []
    for root in load_libraryfolders():
        steamapps = root / "steamapps"
        if steamapps.is_dir():
            dirs.append(steamapps)
    return dirs


def list_steam_games() -> list[SteamGame]:
    games: list[SteamGame] = []
    seen: set[str] = set()
    for steamapps in iter_steamapps_dirs():
        for manifest in sorted(steamapps.glob("appmanifest_*.acf")):
            game = _parse_appmanifest(manifest)
            if game is None or game.app_id in seen:
                continue
            seen.add(game.app_id)
            games.append(game)
    return sorted(games, key=lambda g: g.name.lower())


def discover_steam() -> SteamDiscovery:
    root = steam_root()
    configured = tuple(_libraryfolder_paths_from_vdf())
    accessible = tuple(load_libraryfolders())
    return SteamDiscovery(
        root=root,
        accessible_libraries=accessible,
        configured_libraries=configured,
        game_count=len(list_steam_games()),
    )


def steam_discovery_summary() -> str:
    return "\n".join(discover_steam().summary_lines())


def dir_size(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for root, _dirs, files in os.walk(path, onerror=lambda _err: None):
        for name in files:
            try:
                stat = os.lstat(os.path.join(root, name))
            except OSError:
                continue
            if not os.path.islink(os.path.join(root, name)):
                total += stat.st_size
    return total


def format_bytes(size: int) -> str:
    units = ("B", "KiB", "MiB", "GiB", "TiB")
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def steam_logs_dir() -> Path | None:
    root = steam_root()
    if root is None:
        return None
    logs = root / "logs"
    return logs if logs.is_dir() else None


def proton_log_files(limit: int = 50) -> list[Path]:
    files: list[Path] = []
    logs_dir = steam_logs_dir()
    if logs_dir is not None:
        files.extend(logs_dir.glob("*.txt"))
    for steamapps in iter_steamapps_dirs():
        for compat in steamapps.glob("compatdata/*/"):
            log_path = compat / "config_info"
            if log_path.is_file():
                files.append(log_path)
            for log in compat.rglob("*.log"):
                if log.is_file():
                    files.append(log)
    unique = {str(p.resolve()): p for p in files if p.is_file()}
    ordered = sorted(unique.values(), key=lambda p: p.stat().st_mtime, reverse=True)
    return ordered[:limit]


def shader_cache_dirs() -> list[tuple[str, Path, int]]:
    entries: list[tuple[str, Path, int]] = []
    for steamapps in iter_steamapps_dirs():
        shader_root = steamapps / "shadercache"
        if shader_root.is_dir():
            for child in shader_root.iterdir():
                if child.is_dir() and not child.is_symlink() and child.name.isdigit():
                    entries.append((f"Shader {child.name}", child, dir_size(child)))
        for compat in steamapps.glob("compatdata/*/"):
            app_id = compat.name
            # Only shader caches: never anything under pfx/ (Wine prefix = game saves).
            target = compat / "shadercache"
            if target.is_dir() and not target.is_symlink():
                entries.append((f"Compat {app_id} / shadercache", target, dir_size(target)))
    return sorted(entries, key=lambda item: item[2], reverse=True)


def installed_app_ids() -> set[str]:
    return {game.app_id for game in list_steam_games()}


def list_orphan_compatdata() -> list[tuple[str, Path, int]]:
    known = installed_app_ids()
    entries: list[tuple[str, Path, int]] = []
    for steamapps in iter_steamapps_dirs():
        for compat in steamapps.glob("compatdata/*/"):
            app_id = compat.name
            if not app_id.isdigit() or app_id in known or compat.is_symlink():
                continue
            if int(app_id) == 0 or int(app_id) >= NON_STEAM_APPID_MIN:
                continue  # Proton default prefix / non-Steam shortcut prefixes
            entries.append((f"Orphan AppID {app_id}", compat, dir_size(compat)))
    return sorted(entries, key=lambda item: item[2], reverse=True)


@dataclass(frozen=True)
class SteamLibrary:
    path: Path
    steamapps: Path
    game_count: int
    used_bytes: int


def list_steam_libraries() -> list[SteamLibrary]:
    libraries: list[SteamLibrary] = []
    for root in load_libraryfolders():
        steamapps = root / "steamapps"
        if not steamapps.is_dir():
            continue
        games = [p for p in steamapps.glob("appmanifest_*.acf")]
        used = dir_size(steamapps / "common") + dir_size(steamapps / "compatdata")
        libraries.append(SteamLibrary(root, steamapps, len(games), used))
    return libraries


def find_duplicate_installs() -> list[tuple[str, str, Path]]:
    """Same AppID manifest in multiple library folders (unusual but possible)."""
    seen: dict[str, list[Path]] = {}
    for root in load_libraryfolders():
        steamapps = root / "steamapps"
        if not steamapps.is_dir():
            continue
        for manifest in steamapps.glob("appmanifest_*.acf"):
            game = _parse_appmanifest(manifest)
            if game is None:
                continue
            seen.setdefault(game.app_id, []).append(manifest.parent.parent)
    duplicates: list[tuple[str, str, Path]] = []
    names = {game.app_id: game.name for game in list_steam_games()}
    for app_id, roots in seen.items():
        if len(roots) < 2:
            continue
        name = names.get(app_id, app_id)
        for root in roots:
            duplicates.append((app_id, name, root))
    return duplicates


def _find_appmanifest(app_id: str) -> Path | None:
    for steamapps in iter_steamapps_dirs():
        manifest = steamapps / f"appmanifest_{app_id}.acf"
        if manifest.is_file():
            return manifest
    return None


def playtime_minutes(app_id: str) -> int | None:
    """Total playtime in minutes, from the active user's localconfig.vdf (not in appmanifests)."""
    config_path = _active_localconfig()
    if config_path is None:
        return None
    try:
        text = config_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    span = _app_block_span(text, app_id)
    if span is None:
        return None
    found = _block_value(text, span, "Playtime")
    if found is None or not found[0].isdigit():
        return None
    return int(found[0])


def list_playtimes() -> list[tuple[str, str, int]]:
    rows: list[tuple[str, str, int]] = []
    for game in list_steam_games():
        minutes = playtime_minutes(game.app_id)
        if minutes is not None and minutes > 0:
            rows.append((game.app_id, game.name, minutes))
    return sorted(rows, key=lambda row: row[2], reverse=True)


def screenshot_dirs() -> list[tuple[str, Path, int]]:
    root = steam_root()
    if root is None:
        return []
    entries: list[tuple[str, Path, int]] = []
    userdata = root / "userdata"
    if not userdata.is_dir():
        return entries
    for shots in userdata.glob("*/760/remote/*/screenshots"):
        if shots.is_dir():
            count = sum(1 for p in shots.iterdir() if p.is_file())
            entries.append((shots.parent.name, shots, count))
    return sorted(entries, key=lambda item: item[2], reverse=True)


def controller_config_path() -> Path | None:
    root = steam_root()
    if root is None:
        return None
    path = root / "config" / "configset_controller.vdf"
    return path if path.is_file() else None


def _localconfig_paths() -> list[Path]:
    root = steam_root()
    if root is None:
        return []
    userdata = root / "userdata"
    if not userdata.is_dir():
        return []
    paths: list[Path] = []
    for entry in userdata.iterdir():
        if not entry.is_dir() or not entry.name.isdigit():
            continue
        config = entry / "config" / "localconfig.vdf"
        if config.is_file():
            paths.append(config)
    return paths


# --- localconfig.vdf (text VDF) helpers ------------------------------------------------
# Steam keeps per-game data under UserLocalConfigStore/Software/Valve/Steam/apps/<appid>.
_APPS_PATH = ("software", "valve", "steam", "apps")


def _escape_vdf(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _unescape_vdf(value: str) -> str:
    out: list[str] = []
    it = iter(value)
    for char in it:
        if char == "\\":
            nxt = next(it, "")
            out.append({"n": "\n", "t": "\t"}.get(nxt, nxt))
        else:
            out.append(char)
    return "".join(out)


def _vdf_tokens(text: str):
    """Yield (kind, value, start, end): kind is "str", "{" or "}". Handles \\" escapes and // comments."""
    pos = 0
    length = len(text)
    while pos < length:
        char = text[pos]
        if char == '"':
            end = pos + 1
            while end < length and text[end] != '"':
                end += 2 if text[end] == "\\" else 1
            yield "str", text[pos + 1 : end], pos, end + 1
            pos = end + 1
        elif char in "{}":
            yield char, char, pos, pos + 1
            pos += 1
        elif char == "/" and text.startswith("//", pos):
            nl = text.find("\n", pos)
            pos = length if nl == -1 else nl + 1
        else:
            pos += 1


def _app_block_span(text: str, app_id: str) -> tuple[int, int] | None:
    """(index of '{', index of matching '}') of apps/<app_id>, scoped to Software/Valve/Steam/apps."""
    stack: list[str] = []
    pending: str | None = None
    target: int | None = None
    for kind, value, start, _end in _vdf_tokens(text):
        if kind == "str":
            pending = value if pending is None else None  # key, or value of a key/value pair
        elif kind == "{":
            key = (pending or "").lower()
            stack.append(key)
            pending = None
            if target is None and tuple(stack[1:-1]) == _APPS_PATH and key == app_id:
                target = start
                target_depth = len(stack)
        elif kind == "}":
            if target is not None and len(stack) == target_depth:
                return target, start
            if stack:
                stack.pop()
            pending = None
    return None


def _block_value(text: str, span: tuple[int, int], key: str) -> tuple[str, int, int] | None:
    """Direct child key/value of a block: (raw value, value token start, end)."""
    depth = 0
    pending: tuple[str, int] | None = None
    for kind, value, start, end in _vdf_tokens(text[span[0] : span[1] + 1]):
        if kind == "{":
            depth += 1
            pending = None
        elif kind == "}":
            depth -= 1
            pending = None
        elif depth == 1:
            if pending is None:
                pending = (value, start)
            else:
                if pending[0].lower() == key.lower():
                    return value, span[0] + start, span[0] + end
                pending = None
    return None


def _patch_launch_options(text: str, app_id: str, options: str) -> str | None:
    span = _app_block_span(text, app_id)
    if span is None:
        return None
    escaped = _escape_vdf(options)
    found = _block_value(text, span, "LaunchOptions")
    if found is not None:
        _raw, start, end = found
        return text[:start] + f'"{escaped}"' + text[end:]
    close = span[1]
    line_start = text.rfind("\n", 0, close) + 1
    indent = text[line_start:close] if text[line_start:close].strip() == "" else ""
    return text[:close] + f'\t"LaunchOptions"\t\t"{escaped}"\n{indent}' + text[close:]


def _active_localconfig() -> Path | None:
    paths = _localconfig_paths()
    if not paths:
        return None
    return max(paths, key=lambda p: p.stat().st_mtime)


def get_steam_launch_options(app_id: str) -> str:
    """Read per-game launch options from the most recently updated Steam user config."""
    config_path = _active_localconfig()
    if config_path is None:
        return ""
    try:
        text = config_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    span = _app_block_span(text, app_id)
    if span is None:
        return ""
    found = _block_value(text, span, "LaunchOptions")
    return _unescape_vdf(found[0]) if found else ""


def steam_is_running() -> bool | None:
    """True/False on the host; None inside a Flatpak sandbox (host PIDs are not visible)."""
    if Path("/.flatpak-info").exists():
        return None
    pid_file = Path.home() / ".steam" / "steam.pid"
    try:
        pid = int(pid_file.read_text().strip())
    except (OSError, ValueError):
        return False
    try:
        comm = Path(f"/proc/{pid}/comm").read_text().strip().lower()
    except OSError:
        return False
    return "steam" in comm


def set_steam_launch_options(app_id: str, options: str) -> Path:
    """Write launch options into Steam localconfig.vdf (active user).

    Keeps a timestamped .bak copy and replaces the file atomically. Steam must be
    closed: it rewrites localconfig.vdf on exit and would drop the change.
    """
    if steam_is_running():
        raise RuntimeError("Steam is running — close Steam first (it overwrites localconfig.vdf on exit).")
    config_path = _active_localconfig()
    if config_path is None:
        raise FileNotFoundError("Steam userdata config not found")
    text = config_path.read_text(encoding="utf-8", errors="strict")
    patched = _patch_launch_options(text, app_id, options)
    if patched is None:
        raise ValueError(
            f"AppID {app_id} not in Steam config — launch the game once in Steam, then retry."
        )
    import os
    import shutil
    from datetime import datetime

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(config_path, config_path.with_name(f"{config_path.name}.bak-{stamp}"))
    tmp = config_path.with_name(f".{config_path.name}.tmp")
    tmp.write_text(patched, encoding="utf-8")
    os.replace(tmp, config_path)
    return config_path
