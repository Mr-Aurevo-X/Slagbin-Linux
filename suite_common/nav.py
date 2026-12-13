# SPDX-License-Identifier: GPL-3.0-or-later
"""Sidebar navigation using Gtk.ListBox (Uni-UI compatible)."""

from __future__ import annotations

from collections.abc import Callable

from gi.repository import Gtk


class SimpleNav(Gtk.ListBox):
    def __init__(
        self,
        items: list[tuple[str, str]],
        *,
        on_selected: Callable[[str], None],
        initial: str,
    ) -> None:
        super().__init__()
        self.add_css_class("navigation-sidebar")
        self.set_selection_mode(Gtk.SelectionMode.NONE)
        self._on_selected = on_selected
        self._keys: list[str] = []
        self._suppress = False

        for key, label in items:
            self._keys.append(key)
            row = Gtk.ListBoxRow()
            row.set_activatable(True)
            row.set_selectable(True)
            lbl = Gtk.Label(label=label, xalign=0)
            lbl.set_margin_start(12)
            lbl.set_margin_end(12)
            lbl.set_margin_top(10)
            lbl.set_margin_bottom(10)
            row.set_child(lbl)
            row.key = key  # type: ignore[attr-defined]
            self.append(row)

        self.connect("row-activated", self._on_row_activated)
        self.select(initial)

    def update_labels(self, labels: dict[str, str]) -> None:
        for index, key in enumerate(self._keys):
            row = self.get_row_at_index(index)
            if row is None:
                continue
            child = row.get_child()
            if isinstance(child, Gtk.Label):
                child.set_label(labels.get(key, key))

    def _on_row_activated(self, _box: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        if self._suppress:
            return
        key = getattr(row, "key", None)
        if isinstance(key, str):
            self._on_selected(key)

    def select(self, key: str) -> None:
        row = self.get_row_at_index(self._keys.index(key)) if key in self._keys else None
        if row is None:
            return
        self._suppress = True
        self.select_row(row)
        self._suppress = False
