# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

from gi.repository import Adw, Gtk

from suite_common.window_base import BaseMainWindow
from ui.pages.clean_page import CleanPage
from ui.pages.orphans_page import OrphansPage


class MainWindow(BaseMainWindow):
    def __init__(self, application: Adw.Application) -> None:
        super().__init__(
            application,
            default_page="clean",
            nav_items=[("clean", "page_clean"), ("orphans", "page_orphans")],
            page_factory=self._factory,
        )

    def _factory(self, key: str) -> Gtk.Widget:
        if key == "clean":
            return CleanPage(self)
        if key == "orphans":
            return OrphansPage(self)
        raise KeyError(key)
