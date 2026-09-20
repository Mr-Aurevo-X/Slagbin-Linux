# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations
from pathlib import Path
from ui_kit.donation_urls import DONATE_DISCORD

APP_NAME = "Slagbin"
APP_VERSION = "1.1.1"
CONFIG_APP_ID = "linux-flatpak-slagbin"
UI_LANGUAGE = "fr"

DONATE_URLS = {
    "discord": DONATE_DISCORD,
}

DONATE_MESSAGE = {
    "fr": "Apps Mr-Aurevo-X gratuites. Soutien optionnel : Discord ou crypto (onglet Soutien).",
    "en": "Mr-Aurevo-X apps are free. Optional support: Discord or crypto (Support tab).",
}

_KIT_ROOT = Path(__file__).resolve().parent
_LEGAL_DIR = _KIT_ROOT / "legal"


def _read_legal_file(name: str, fallback: str) -> str:
    path = _LEGAL_DIR / name
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return fallback


LEGAL_RGPD = _read_legal_file("rgpd.md", "Données locales uniquement (préférences). Aucune télémétrie.")
LEGAL_CGU = _read_legal_file("cgu.md", "Usage personnel. Logiciel fourni en l'état.")
LEGAL_LICENSES = _read_legal_file("licenses.md", "GPL-3.0-or-later")


def app_line() -> str:
    return f"{APP_NAME} {APP_VERSION}".strip()
