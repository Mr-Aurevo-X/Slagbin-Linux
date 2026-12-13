# SPDX-License-Identifier: GPL-3.0-or-later
"""Host system probes via flatpak-spawn (or direct exec outside sandbox)."""

from __future__ import annotations

import ipaddress
import re
import shutil
import subprocess
from pathlib import Path

_HOST_CWD = "/"
_HOST_FLATPAK_SPAWN = Path("/usr/bin/flatpak-spawn")
_HOST_RUN_BIN = Path("/app/bin/mraurevox-host-run")


def _inside_flatpak() -> bool:
    return Path("/.flatpak-info").exists()


def _spawn_argv(argv: list[str]) -> list[str]:
    if not _inside_flatpak():
        return argv
    if _HOST_RUN_BIN.is_file():
        return [str(_HOST_RUN_BIN), *argv]
    spawn = str(_HOST_FLATPAK_SPAWN) if _HOST_FLATPAK_SPAWN.is_file() else "flatpak-spawn"
    return [spawn, "--host", f"--directory={_HOST_CWD}", *argv]


def _host_command(argv: list[str], timeout: int = 10) -> tuple[bool, str]:
    command = _spawn_argv(argv)
    try:
        proc = subprocess.run(  # noqa: S603
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    output = (proc.stdout or "").strip()
    error = (proc.stderr or "").strip()
    if proc.returncode != 0:
        detail = error or output or f"exit code {proc.returncode}"
        if _inside_flatpak() and "Portal call failed" in detail:
            detail = (
                f"{detail}\n"
                "(Flatpak: vérifiez --talk-name=org.freedesktop.Flatpak et relancez l'app.)"
            )
        return False, detail
    return True, output or error


_HOSTNAME = re.compile(r"^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9.\-]*[A-Za-z0-9])?$")


def valid_ping_target(host: str) -> bool:
    """Hostname, IPv4 or IPv6 literal — never something ping could read as an option."""
    host = host.strip()
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return bool(_HOSTNAME.match(host))


def ping_host(host: str, count: int = 3) -> tuple[bool, str]:
    host = host.strip()
    if not valid_ping_target(host):
        return False, f"Invalid host: {host!r}"
    ping = shutil.which("ping") or "/usr/bin/ping"
    ok, output = _host_command([ping, "-c", str(count), "-W", "2", "--", host], timeout=15)
    return ok, output


def thermal_summary() -> tuple[bool, str]:
    shell = shutil.which("bash") or "/bin/bash"
    ok, output = _host_command(
        [
            shell,
            "-c",
            "grep -H . /sys/class/thermal/thermal_zone*/temp 2>/dev/null | head -20",
        ],
        timeout=8,
    )
    if not ok:
        return False, output or "Host thermal probe failed."
    if not output:
        return False, "No thermal zones found on host (/sys/class/thermal)."
    lines: list[str] = []
    for line in output.splitlines():
        match = re.search(r"thermal_zone(\d+)/temp:([0-9]+)", line)
        if match:
            temp_c = int(match.group(2)) / 1000.0
            lines.append(f"Zone {match.group(1)}: {temp_c:.1f} °C")
    if lines:
        return True, "\n".join(lines)
    return True, output


def audio_sinks() -> list[str]:
    pactl = shutil.which("pactl") or "/usr/bin/pactl"
    ok, output = _host_command([pactl, "list", "short", "sinks"], timeout=8)
    if not ok or not output:
        return []
    return [line.split("\t")[1] for line in output.splitlines() if "\t" in line]


def set_default_audio_sink(sink: str) -> tuple[bool, str]:
    pactl = shutil.which("pactl") or "/usr/bin/pactl"
    return _host_command([pactl, "set-default-sink", sink], timeout=8)
