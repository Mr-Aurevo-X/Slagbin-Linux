# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations
from suite_common.i18n_base import set_language as _set, language as _lang, t as _t

_STRINGS: dict[str, dict[str, str]] = {
    "page_clean": {"fr": "Caches", "en": "Caches"},
    "page_orphans": {"fr": "Orphelins", "en": "Orphans"},
    "clean_intro": {
        "fr": "Liste les caches shaders et dossiers compatdata volumineux sur toutes les bibliothèques Steam accessibles.",
        "en": "Lists shader caches and large compatdata folders across all accessible Steam libraries.",
    },
    "orphans_intro": {
        "fr": "Compatdata Proton dont l'AppID n'a plus de jeu installé (toutes bibliothèques).",
        "en": "Proton compatdata whose AppID has no installed game (all libraries).",
    },
    "clean_hint": {"fr": "Cliquez sur Scanner pour lister les caches.", "en": "Click Scan to list caches."},
    "orphans_hint": {
        "fr": "Cliquez sur Scanner pour lister les orphelins.",
        "en": "Click Scan to list orphan folders.",
    },
    "scan": {"fr": "Scanner", "en": "Scan"},
    "delete": {"fr": "Supprimer", "en": "Delete"},
    "no_caches": {"fr": "Aucun cache trouvé.", "en": "No caches found."},
    "no_orphans": {"fr": "Aucun dossier orphelin.", "en": "No orphan folders."},
    "found_total": {
        "fr": "{count} entrées — {size} au total",
        "en": "{count} entries — {size} total",
    },
    "deleted": {"fr": "Supprimé : {path}", "en": "Deleted: {path}"},
    "error": {"fr": "Erreur : {message}", "en": "Error: {message}"},
}


def set_language(lang: str) -> None:
    _set(lang)


def language() -> str:
    return _lang()


def t(key: str, **kwargs: object) -> str:
    code = _lang()
    entry = _STRINGS.get(key, {})
    if entry:
        text = entry.get(code) or entry.get("fr") or key
        return text.format(**kwargs) if kwargs else text
    return _t(key, **kwargs)
