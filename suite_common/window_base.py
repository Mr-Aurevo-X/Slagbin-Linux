# SPDX-License-Identifier: GPL-3.0-or-later
"""Uni-UI shell window base for suite apps."""

from __future__ import annotations

import threading
from typing import Any, Callable

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from core import i18n, settings as app_settings, updater
from suite_common import updater as base_updater
from suite_common.compat import present_alert, set_bin_child
from suite_common.i18n_base import t as base_t
from suite_common.nav import SimpleNav
from ui_kit.dialogs.update import present as present_update_dialog
from ui_kit.shell import ShellLayout, build_main_layout


class BaseMainWindow(Adw.ApplicationWindow):
    def __init__(
        self,
        application: Adw.Application,
        *,
        default_page: str,
        nav_items: list[tuple[str, str]],
        page_factory: Callable[[str], Gtk.Widget],
    ) -> None:
        super().__init__(
            application=application,
            title=f"{updater.app_display_name()} {updater.local_version()}",
        )
        self.add_css_class("uni-window")
        self.set_default_size(960, 640)
        self._settings = app_settings.load_settings()
        i18n.set_language(str(self._settings.get("language") or "fr"))
        self._default_page = default_page
        self._nav_label_keys = {page_key: label_key for page_key, label_key in nav_items}
        self._page_factory = page_factory
        self._page_titles = self._build_page_titles()
        self._toast = Adw.ToastOverlay()
        self._stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self._pages: dict[str, Gtk.Widget] = {}
        self._nav = SimpleNav(
            [(page_key, self._page_titles[page_key]) for page_key, _ in nav_items],
            on_selected=self.show_page,
            initial=default_page,
        )
        last_page = str(self._settings.get("last_page") or default_page)
        if last_page not in self._page_titles:
            last_page = default_page
        self._ensure_page(last_page)
        layout = build_main_layout(
            self._nav,
            self._stack,
            page_title=self._page_titles.get(last_page, last_page),
            lang=i18n.language(),
        )
        layout.attach_chrome_buttons(
            self,
            on_check_updates=self._manual_check_updates,
            on_language_toggle=self._apply_language,
            current_language=i18n.language(),
            settings_snapshot=self._settings,
            current_version=updater.local_version(),
            on_settings_save=self._save_prefs,
        )
        self._layout: ShellLayout = layout
        set_bin_child(self._toast, layout.widget)
        set_bin_child(self, self._toast)
        self._show_page(last_page, persist=False)
        self._logged_mapped = False
        self.connect("map", self._on_window_mapped)

    def toast_overlay(self) -> Adw.ToastOverlay:
        return self._toast

    def _build_page_titles(self) -> dict[str, str]:
        return {page_key: i18n.t(label_key) for page_key, label_key in self._nav_label_keys.items()}

    def _ensure_page(self, key: str) -> Gtk.Widget:
        page = self._pages.get(key)
        if page is not None:
            return page
        page = self._page_factory(key)
        self._pages[key] = page
        self._stack.add_named(page, key)
        return page

    def _show_page(self, key: str, *, persist: bool = True) -> None:
        self._ensure_page(key)
        self._stack.set_visible_child_name(key)
        self._layout.set_page_title(self._page_titles.get(key, key))
        if isinstance(self._nav, SimpleNav):
            self._nav.select(key)
        if persist:
            self._persist(last_page=key)

    def show_page(self, key: str) -> None:
        self._show_page(key)

    def _reload_pages(self, current: str) -> None:
        for widget in self._pages.values():
            self._stack.remove(widget)
        self._pages.clear()
        self._show_page(current, persist=False)

    def _on_window_mapped(self, *_args: object) -> None:
        if self._logged_mapped:
            return
        self._logged_mapped = True
        if app_settings.needs_language_prompt(self._settings):
            GLib.idle_add(self._prompt_language)
        else:
            GLib.timeout_add(2000, self._maybe_check_updates)

    def _prompt_language(self) -> bool:
        if not app_settings.needs_language_prompt(self._settings):
            return False

        def on_resp(response: str) -> None:
            if response not in {"fr", "en"}:
                return
            self._apply_language(response)
            GLib.timeout_add(400, self._maybe_check_updates)

        present_alert(
            self,
            i18n.t("welcome_lang"),
            i18n.t("welcome_lang_body"),
            [("fr", "Français"), ("en", "English")],
            suggested="fr",
            on_response=on_resp,
        )
        return False

    def _apply_language(self, lang: str) -> None:
        i18n.set_language(lang)
        self._persist(language=lang, language_chosen=True)
        self._page_titles = self._build_page_titles()
        if isinstance(self._nav, SimpleNav):
            self._nav.update_labels(self._page_titles)
        self._layout.update_language_button(lang)
        self._layout.update_chrome_texts(lang)
        current = self._stack.get_visible_child_name() or self._default_page
        self._reload_pages(current)

    def _save_prefs(self, snapshot: dict[str, Any]) -> None:
        self._persist(**{key: value for key, value in snapshot.items() if self._settings.get(key) != value})

    def _persist(self, **changes: Any) -> None:
        """Save only these keys: pages write their own settings to the same file."""
        self._settings.update(app_settings.load_settings())
        self._settings.update(changes)
        app_settings.save_settings(self._settings)

    def _auto_update_enabled(self) -> bool:
        # Opt-in only: no network access at startup unless the user enabled it.
        return self._settings.get("check_updates_on_start") is True

    def _maybe_check_updates(self) -> bool:
        if self._auto_update_enabled():
            self._check_updates_async(manual=False)
        return False

    def _manual_check_updates(self) -> None:
        self._check_updates_async(manual=True)

    def _check_updates_async(self, *, manual: bool) -> None:
        """Network I/O runs in a worker thread (bounded timeout) so the UI never freezes."""
        if getattr(self, "_update_check_running", False):
            return
        self._update_check_running = True

        def worker() -> None:
            info: dict | None = None
            error = ""
            try:
                info = updater.check_for_update(raise_on_error=manual)
            except base_updater.ReleasesUnavailable as exc:
                error = base_t("update_unavailable", repo=str(exc))
            except Exception as exc:  # noqa: BLE001 — offline, DNS, HTTP errors…
                error = base_t("update_check_failed", detail=str(exc) or exc.__class__.__name__)
            GLib.idle_add(self._on_update_result, info, error, manual)

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_result(self, info: dict | None, error: str, manual: bool) -> bool:
        self._update_check_running = False
        if info:
            present_update_dialog(
                self,
                "",
                updater.format_update_dialog_body(info),
                updater.format_update_dialog_commands(info),
                new_version=str(info.get("version") or "?"),
            )
        elif manual:
            body = error or base_t("update_up_to_date")
            present_alert(self, base_t("update_title"), body, [("ok", base_t("ok"))])
        return False
