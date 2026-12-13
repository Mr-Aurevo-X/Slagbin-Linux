# SPDX-License-Identifier: GPL-3.0-or-later
"""Small GTK helper to show Steam discovery status."""

from __future__ import annotations

from gi.repository import Gtk

from suite_common.steam_library import steam_discovery_summary


def steam_status_label() -> Gtk.Label:
    label = Gtk.Label(label=steam_discovery_summary())
    label.set_wrap(True)
    label.set_xalign(0)
    label.add_css_class("dim-label")
    label.set_selectable(True)
    return label
