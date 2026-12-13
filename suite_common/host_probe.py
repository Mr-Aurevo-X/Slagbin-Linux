# SPDX-License-Identifier: GPL-3.0-or-later
"""Host system probes via flatpak-spawn (or direct exec outside sandbox)."""

from __future__ import annotations

import ipaddress
import re
import shutil
import subprocess
from dataclasses import dataclass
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


SYSFS = Path("/sys")
_TEMP_INPUT = re.compile(r"^temp(\d+)_input$")
# hwmon driver name -> kind shown to the user (driver name kept in brackets).
_KINDS = (
    (("k10temp", "zenpower", "coretemp", "cpu_thermal"), "CPU"),
    (("nvme", "drivetemp"), "Disk"),
    (("nct", "it87", "it86", "f71", "w83", "asus", "gigabyte_wmi", "dell_smm", "acpitz"), "Motherboard"),
    (("amdgpu", "nouveau", "radeon", "i915", "xe"), "GPU"),
    (("r8169", "r8152", "igb", "igc", "e1000", "iwlwifi", "mt79", "ath1"), "Network"),
)


@dataclass(frozen=True)
class TempReading:
    kind: str
    source: str
    label: str
    celsius: float

    def line(self) -> str:
        return f"{self.kind:<12} {self.label:<24} {self.celsius:6.1f} °C   ({self.source})"


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None


def _kind(source: str) -> str:
    low = source.lower()
    for prefixes, kind in _KINDS:
        if low.startswith(prefixes):
            return kind
    return "Other"


def _plausible(celsius: float) -> bool:
    return -40.0 <= celsius <= 150.0 and celsius != 0.0


def _sorted_dirs(folder: Path, prefix: str) -> list[Path]:
    try:
        entries = [p for p in folder.iterdir() if p.name.startswith(prefix)]
    except OSError:
        return []
    return sorted(entries, key=lambda p: (len(p.name), p.name))


def hwmon_readings(sys_root: Path = SYSFS) -> list[TempReading]:
    """Read-only: /sys/class/hwmon/*/temp*_input (millidegrees) with temp*_label and name."""
    readings: list[TempReading] = []
    for hw in _sorted_dirs(sys_root / "class" / "hwmon", "hwmon"):
        source = _read(hw / "name") or hw.name
        try:
            inputs = sorted(
                (int(m.group(1)), f) for f in hw.iterdir() if (m := _TEMP_INPUT.match(f.name))
            )
        except OSError:
            continue
        labels_seen: dict[str, int] = {}
        found: list[tuple[int, str]] = []
        for index, path in inputs:
            raw = _read(path)
            try:
                celsius = int(raw or "") / 1000.0
            except ValueError:
                continue
            if not _plausible(celsius):
                continue
            label = _read(hw / f"temp{index}_label") or f"temp{index}"
            labels_seen[label] = labels_seen.get(label, 0) + 1
            found.append((index, label))
            readings.append(TempReading(_kind(source), source, label, celsius))
        # Same label twice on one chip (nct6687 does this): add the sensor index.
        dupes = {label for label, count in labels_seen.items() if count > 1}
        if dupes:
            start = len(readings) - len(found)
            for offset, (index, label) in enumerate(found):
                if label in dupes:
                    r = readings[start + offset]
                    readings[start + offset] = TempReading(r.kind, r.source, f"{label} (temp{index})", r.celsius)
    return readings


def thermal_zone_readings(sys_root: Path = SYSFS) -> list[TempReading]:
    """Read-only: /sys/class/thermal/thermal_zone*/temp with the zone type."""
    readings: list[TempReading] = []
    for zone in _sorted_dirs(sys_root / "class" / "thermal", "thermal_zone"):
        try:
            celsius = int(_read(zone / "temp") or "") / 1000.0
        except ValueError:
            continue
        if not _plausible(celsius):
            continue
        source = _read(zone / "type") or zone.name
        readings.append(TempReading(_kind(source), source, zone.name, celsius))
    return readings


def nvidia_readings() -> list[TempReading]:
    """NVIDIA GPUs through the host's nvidia-smi, if installed (read-only query, no network)."""
    if not _inside_flatpak() and not shutil.which("nvidia-smi"):
        return []
    ok, output = _host_command(
        ["nvidia-smi", "--query-gpu=name,temperature.gpu", "--format=csv,noheader,nounits"], timeout=8
    )
    if not ok:
        return []
    readings: list[TempReading] = []
    for line in output.splitlines():
        name, _, temp = line.rpartition(",")
        try:
            celsius = float(temp.strip())
        except ValueError:
            continue
        if name.strip() and _plausible(celsius):
            readings.append(TempReading("GPU", "nvidia-smi", name.strip(), celsius))
    return readings


NO_SENSOR_MESSAGE = (
    "No temperature sensor found.\n"
    "Checked: /sys/class/hwmon (CPU, disks, motherboard, AMD/Intel GPU), "
    "/sys/class/thermal (thermal zones) and nvidia-smi (NVIDIA GPU).\n"
    "On some boards the motherboard sensors need a kernel module (for example nct6683/nct6687 or it87)."
)


def thermal_summary(sys_root: Path = SYSFS, *, include_nvidia: bool = True) -> tuple[bool, str]:
    readings = hwmon_readings(sys_root)
    if not readings:  # thermal zones usually repeat hwmon values: only a fallback
        readings = thermal_zone_readings(sys_root)
    if include_nvidia:
        readings += nvidia_readings()
    if not readings:
        return False, NO_SENSOR_MESSAGE
    order = {"CPU": 0, "GPU": 1, "Disk": 2, "Motherboard": 3, "Network": 4, "Other": 5}
    readings.sort(key=lambda r: order.get(r.kind, 9))
    return True, "\n".join(r.line() for r in readings)


def audio_sinks() -> list[str]:
    pactl = shutil.which("pactl") or "/usr/bin/pactl"
    ok, output = _host_command([pactl, "list", "short", "sinks"], timeout=8)
    if not ok or not output:
        return []
    return [line.split("\t")[1] for line in output.splitlines() if "\t" in line]


def set_default_audio_sink(sink: str) -> tuple[bool, str]:
    pactl = shutil.which("pactl") or "/usr/bin/pactl"
    return _host_command([pactl, "set-default-sink", sink], timeout=8)
