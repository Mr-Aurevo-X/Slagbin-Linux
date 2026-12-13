# SPDX-License-Identifier: GPL-3.0-or-later
"""Coming soon placeholder page."""

from __future__ import annotations

from gi.repository import Adw, Gtk

from core import i18n


def build_coming_soon_page() -> Gtk.Widget:
    clamp = Adw.Clamp()
    clamp.set_maximum_size(720)
    clamp.set_margin_top(24)
    clamp.set_margin_bottom(24)
    clamp.set_margin_start(24)
    clamp.set_margin_end(24)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    title = Gtk.Label(label=i18n.t("coming_soon_title"))
    title.add_css_class("title-1")
    title.set_halign(Gtk.Align.START)
    body = Gtk.Label(label=i18n.t("coming_soon_body"))
    body.set_wrap(True)
    body.set_xalign(0)
    body.add_css_class("dim-label")
    box.append(title)
    box.append(body)
    clamp.set_child(box)
    return clamp
