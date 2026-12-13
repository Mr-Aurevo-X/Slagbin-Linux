# Slagbin 1.2.1

Flatpak only: download `io.github.mraurevox.slagbin.flatpak`, check its SHA-256, then
`flatpak install --user -y ./io.github.mraurevox.slagbin.flatpak` (needs `org.gnome.Platform//51` from Flathub).

Same application ID (`io.github.mraurevox.slagbin`): your settings and data are kept.

## Changes

- Steam folders (`~/.local/share/Steam`, `~/.steam`, Flatpak Steam data) and removable drives under `/run/media` are now writable from the Flatpak, so deleting a shader cache or an orphan Proton prefix works there (it failed before with a read-only error). Each deletion still asks for confirmation.
- If a folder is still refused (`/mnt`, `/media`, or a drive mounted read-only), Slagbin checks before deleting and shows a clear message; nothing is half-deleted.
