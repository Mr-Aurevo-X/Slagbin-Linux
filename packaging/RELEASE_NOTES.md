# Slagbin 1.2.0

First release from the standalone `Slagbin-Linux` repository. Flatpak only: download
`io.github.mraurevox.slagbin.flatpak`, check its SHA-256, then
`flatpak install --user -y ./io.github.mraurevox.slagbin.flatpak` (needs `org.gnome.Platform//51` from Flathub).

Same application ID as before (`io.github.mraurevox.slagbin`): your settings and data are kept.

## Changes

- New app icon (SVG, with 128/256/512 px PNG).
- Sidebar: rows are always repainted (avoids drawing trails with GTK 4.24 GPU renderers).
- README: the app is marked as beta.
- Deletions are validated: only Steam shader caches and orphan Proton prefixes of Steam store games, with a confirmation; non-Steam shortcuts and installed games are never touched.
- The update check (manual, or at startup if you turn it on; off by default) now looks at the
  releases of `Mr-Aurevo-X/Slagbin-Linux`.
- GNOME 51 runtime. Licensed GPL-3.0-or-later; privacy, security and terms documents added.
