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
    "write_denied": {
        "fr": "Rien n'a été supprimé : Slagbin n'a pas le droit d'écrire dans {path}. Le Flatpak autorise l'écriture dans les dossiers Steam (~/.local/share/Steam, ~/.steam, Steam Flatpak) et /run/media ; /mnt et /media restent en lecture seule. Vérifiez aussi que le disque est monté en écriture.",
        "en": "Nothing was deleted: Slagbin may not write to {path}. The Flatpak can write to the Steam folders (~/.local/share/Steam, ~/.steam, Flatpak Steam) and /run/media; /mnt and /media stay read-only. Also check that the drive is mounted read-write.",
    },
    "cancel": {"fr": "Annuler", "en": "Cancel"},
    "confirm_delete_title": {"fr": "Supprimer ce cache ?", "en": "Delete this cache?"},
    "confirm_delete_body": {
        "fr": "{path}\n\n{size} seront supprimés définitivement. Steam recompilera les shaders au prochain lancement du jeu.",
        "en": "{path}\n\n{size} will be permanently deleted. Steam rebuilds shaders on the next game launch.",
    },
    "confirm_orphan_title": {"fr": "Supprimer ce préfixe Proton ?", "en": "Delete this Proton prefix?"},
    "confirm_orphan_body": {
        "fr": "{path}\n\n{size} seront supprimés définitivement, y compris les sauvegardes locales (non Steam Cloud) que ce jeu aurait laissées dans le préfixe. Action irréversible.",
        "en": "{path}\n\n{size} will be permanently deleted, including any local (non Steam Cloud) saves the game left in the prefix. This cannot be undone.",
    },
    "orphans_unmounted": {
        "fr": "Attention : bibliothèque(s) Steam non montée(s) ({count}). Les jeux qui y sont installés apparaissent comme orphelins — montez-les avant de supprimer.",
        "en": "Warning: {count} Steam library(ies) not mounted. Games installed there show up as orphans — mount them before deleting.",
    },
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
