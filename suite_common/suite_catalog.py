# SPDX-License-Identifier: GPL-3.0-or-later
"""Discover suite Flatpak apps from apps/<slug>/ manifests."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

_SUITE_ID_PREFIX = "io.github.mraurevox."
_EXCLUDED_SLUGS = frozenset({"launcher", "lounge"})


@dataclass(frozen=True)
class SuiteApp:
    app_id: str
    slug: str
    name: str


# Inside a Flatpak there is no apps/ tree (suite_common lives in /app/share), so the
# catalog falls back to this list. tests/test_suite_catalog.py keeps it in sync
# with the apps/*/io.github.mraurevox.*.json manifests.
BUNDLED_CATALOG: tuple[tuple[str, str, str], ...] = (
    ("io.github.mraurevox.deckweave", "deckweave", "Deckweave"),
    ("io.github.mraurevox.diskloom", "diskloom", "Diskloom"),
    ("io.github.mraurevox.forge", "forge", "Forge"),
    ("io.github.mraurevox.modloom", "modloom", "Modloom"),
    ("io.github.mraurevox.patchroll", "patchroll", "Patchroll"),
    ("io.github.mraurevox.primer", "primer", "Primer"),
    ("io.github.mraurevox.relay", "relay", "Relay"),
    ("io.github.mraurevox.runspill", "runspill", "Runspill"),
    ("io.github.mraurevox.slagbin", "slagbin", "Slagbin"),
    ("io.github.mraurevox.snaproll", "snaproll", "Snaproll"),
    ("io.github.mraurevox.vault", "vault", "Vault"),
)


def suite_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _display_name(app_dir: Path, app_id: str, slug: str) -> str:
    desktop = app_dir / "packaging" / "flatpak" / f"{app_id}.desktop"
    if desktop.is_file():
        for line in desktop.read_text(encoding="utf-8").splitlines():
            if line.startswith("Name="):
                return line.split("=", 1)[1].strip()
    return slug.replace("-", " ").title()


def discover_suite_apps(root: Path | None = None) -> list[SuiteApp]:
    base = root or suite_root()
    apps_dir = base / "apps"
    if not apps_dir.is_dir():
        if root is not None:
            return []
        return [SuiteApp(app_id=a, slug=s, name=n) for a, s, n in BUNDLED_CATALOG]

    found: list[SuiteApp] = []
    for manifest in sorted(apps_dir.glob(f"*/{_SUITE_ID_PREFIX}*.json")):
        slug = manifest.parent.name
        if slug in _EXCLUDED_SLUGS:
            continue
        app_id = manifest.stem
        if not app_id.startswith(_SUITE_ID_PREFIX):
            continue
        found.append(
            SuiteApp(
                app_id=app_id,
                slug=slug,
                name=_display_name(manifest.parent, app_id, slug),
            )
        )
    return found
