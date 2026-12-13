# SPDX-License-Identifier: GPL-3.0-or-later
"""ui_kit theme CSS: keep the GTK 4.24 sidebar trails workaround (shared with the Hub apps)."""
from __future__ import annotations

from ui_kit import theme


def test_css_keeps_sidebar_repaint_rule() -> None:
    css = theme.build_css(theme.load_merged_colors())
    assert ".nav-sidebar-root .nav-group-header:not(:hover):not(:active)" in css
    assert ".nav-sidebar-root .nav-subitem row:not(:hover):not(:active):not(:selected):not(.active)" in css
    assert "background-color: rgba(0, 0, 0, 0.01);" in css
