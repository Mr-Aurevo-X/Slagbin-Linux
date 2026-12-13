#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build dist/io.github.mraurevox.slagbin.flatpak (Flatpak only). Needs flatpak, flatpak-builder and the GNOME 51 SDK:
#   flatpak install --user -y flathub org.gnome.Sdk//51 org.gnome.Platform//51
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_ID="io.github.mraurevox.slagbin"
MANIFEST="$ROOT/packaging/flatpak/$APP_ID.json"
OUT="$ROOT/dist"
command -v flatpak-builder >/dev/null || { echo "flatpak-builder not found (Arch: pacman -S flatpak-builder; Debian/Ubuntu: apt install flatpak-builder)"; exit 1; }
mkdir -p "$OUT"
flatpak-builder --force-clean --user --disable-rofiles-fuse \
  --state-dir="$OUT/.flatpak-builder" --repo="$OUT/repo" "$OUT/build" "$MANIFEST"
flatpak build-bundle --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo \
  "$OUT/repo" "$OUT/$APP_ID.flatpak" "$APP_ID"
sha256sum "$OUT/$APP_ID.flatpak" | tee "$OUT/$APP_ID.flatpak.sha256"
echo "Install: flatpak install --user -y --reinstall $OUT/$APP_ID.flatpak"
