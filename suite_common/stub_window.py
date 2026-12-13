# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

from gi.repository import Adw, Gtk

from core import i18n
from suite_common.nav import SimpleNav
from suite_common.pages_stub import build_coming_soon_page
from suite_common.window_base import BaseMainWindow


def _stub_window(app: Adw.Application, page_key: str, page_title_key: str) -> MainWindow:
    class MainWindow(BaseMainWindow):
        def __init__(self, application: Adw.Application) -> None:
            nav = SimpleNav(
                [(page_key, i18n.t(page_title_key))],
                on_selected=self.show_page,
                initial=page_key,
            )
            super().__init__(
                application,
                default_page=page_key,
                page_titles={page_key: i18n.t(page_title_key)},
                page_factory=lambda _k: build_coming_soon_page(),
                nav_widget=nav,
            )

    return MainWindow(app)
