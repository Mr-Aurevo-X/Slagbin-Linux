# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import threading
from pathlib import Path

from gi.repository import Adw, GLib, Gtk

from core import i18n
from core.cache_cleaner import delete_orphan, describe_error
from suite_common.compat import confirm_destructive
from suite_common.steam_library import discover_steam, format_bytes, list_orphan_compatdata


class OrphansPage(Gtk.Box):
    def __init__(self, window: Adw.ApplicationWindow) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self._window = window
        self.set_margin_top(16)
        self.set_margin_bottom(16)
        self.set_margin_start(16)
        self.set_margin_end(16)
        self.set_vexpand(True)
        intro = Gtk.Label(label=i18n.t("orphans_intro"))
        intro.set_wrap(True)
        intro.set_xalign(0)
        self.append(intro)
        scan = Gtk.Button(label=i18n.t("scan"))
        scan.connect("clicked", self._scan)
        self.append(scan)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        self._list = Gtk.ListBox()
        self._list.add_css_class("boxed-list")
        scroll.set_child(self._list)
        self.append(scroll)
        self._status = Gtk.Label(label=i18n.t("orphans_hint"))
        self._status.set_wrap(True)
        self._status.set_xalign(0)
        self._status.add_css_class("dim-label")
        self.append(self._status)

    def _scan(self, _btn: Gtk.Button) -> None:
        while child := self._list.get_first_child():
            self._list.remove(child)
        entries = list_orphan_compatdata()
        if not entries:
            self._status.set_text(i18n.t("no_orphans"))
            return
        total = sum(size for _, _, size in entries)
        status = i18n.t("found_total", count=len(entries), size=format_bytes(total))
        discovery = discover_steam()
        unmounted = set(discovery.configured_libraries) - set(discovery.accessible_libraries)
        if unmounted:
            status += "\n" + i18n.t("orphans_unmounted", count=len(unmounted))
        self._status.set_text(status)
        for label, path, size in entries:
            row = Adw.ActionRow(title=label, subtitle=f"{format_bytes(size)} — {path}")
            btn = Gtk.Button(label=i18n.t("delete"))
            btn.add_css_class("destructive-action")
            btn.connect("clicked", self._confirm_delete, path, size)
            row.add_suffix(btn)
            row.set_activatable(False)
            self._list.append(row)

    def _confirm_delete(self, btn: Gtk.Button, path: Path, size: int) -> None:
        confirm_destructive(
            self._window,
            i18n.t("confirm_orphan_title"),
            i18n.t("confirm_orphan_body", path=str(path), size=format_bytes(size)),
            i18n.t("delete"),
            lambda: self._delete(btn, path),
            cancel_label=i18n.t("cancel"),
        )

    def _delete(self, _btn: Gtk.Button, path: Path) -> None:
        def work() -> str | None:
            try:
                delete_orphan(path)
                return None
            except Exception as exc:  # noqa: BLE001
                return describe_error(exc)

        def done(error: str | None) -> None:
            if error:
                self._status.set_text(error)
            else:
                self._status.set_text(i18n.t("deleted", path=str(path)))
            self._scan(_btn)

        def thread_main() -> None:
            GLib.idle_add(done, work())

        threading.Thread(target=thread_main, daemon=True).start()
