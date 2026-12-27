# Changelog — Slagbin

## Unreleased

- Settings: changing page or language no longer overwrites what a page has just saved.

## 1.2.1 — 2026-12-13

- Steam folders (`~/.local/share/Steam`, `~/.steam`, Flatpak Steam data) and removable drives under `/run/media` are now writable from the Flatpak, so deleting a shader cache or an orphan Proton prefix works there (it failed before with a read-only error). Each deletion still asks for confirmation.
- If a folder is still refused (`/mnt`, `/media`, or a drive mounted read-only), Slagbin checks before deleting and shows a clear message; nothing is half-deleted.

## 1.2.0 — 2026-12-13

First release from the standalone `Slagbin-Linux` repository.

- New app icon (SVG, with 128/256/512 px PNG).
- Sidebar: rows are always repainted (avoids drawing trails with GTK 4.24 GPU renderers).
- README: the app is marked as beta.
- Deletions are validated: only Steam shader caches and orphan Proton prefixes of Steam store games, with a confirmation; non-Steam shortcuts and installed games are never touched.
- The update check (manual, or at startup if you turn it on; off by default) now looks at the
  releases of `Mr-Aurevo-X/Slagbin-Linux`.
- GNOME 51 runtime. Licensed GPL-3.0-or-later; privacy, security and terms documents added.

## 1.1.1

Part of the former `linux-flatpak-suite` monorepo (not released separately).
