# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared FR/EN strings for suite apps."""

from __future__ import annotations

_LANG = "fr"

_STRINGS: dict[str, dict[str, str]] = {
    "welcome_lang": {"fr": "Langue", "en": "Language"},
    "welcome_lang_body": {
        "fr": "Choisissez la langue de l'interface.",
        "en": "Choose the interface language.",
    },
    "coming_soon_title": {"fr": "Bientôt disponible", "en": "Coming soon"},
    "coming_soon_body": {
        "fr": "Cette application est en cours de développement.",
        "en": "This application is under development.",
    },
    "update_up_to_date": {"fr": "Aucune mise à jour disponible.", "en": "No update available."},
    "update_check_failed": {
        "fr": "Impossible de vérifier les mises à jour (hors ligne ?).\n{detail}",
        "en": "Could not check for updates (offline?).\n{detail}",
    },
    "update_unavailable": {
        "fr": "Aucune release publiée pour le moment ({repo}).\nRéessayez plus tard.",
        "en": "No release is published yet ({repo}).\nPlease try again later.",
    },
    "update_title": {"fr": "Mises à jour", "en": "Updates"},
    "ok": {"fr": "OK", "en": "OK"},
}


def set_language(lang: str) -> None:
    global _LANG
    _LANG = "en" if str(lang).lower().startswith("en") else "fr"


def language() -> str:
    return _LANG


def t(key: str, **kwargs: object) -> str:
    entry = _STRINGS.get(key, {})
    text = entry.get(_LANG) or entry.get("fr") or key
    if kwargs:
        try:
            return str(text).format(**kwargs)
        except (KeyError, ValueError):
            return str(text)
    return str(text)
