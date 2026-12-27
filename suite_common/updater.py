# SPDX-License-Identifier: GPL-3.0-or-later
"""Opt-in GitHub release check + copy-paste install commands.

Releases are published as Flatpak bundles on GitHub, in `ReleaseConfig.release_repo`
(default RELEASE_REPO). Each app is matched by its asset name
(io.github.mraurevox.<app>.flatpak). The check only runs when the user clicks
"Check for updates" or enabled "check on startup" (off by default). It sends one
anonymous GET to api.github.com and nothing else.
"""

from __future__ import annotations

import json
import re
import ssl
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

_TRANSIENT_HTTP = frozenset({502, 503, 504})
RELEASE_REPO = "Mr-Aurevo-X/linux-flatpak-releases"
HTTP_TIMEOUT = 8.0
# The repositories move from the first owner to the second; GitHub redirects the old address.
RELEASE_OWNERS = ("Mr-Aurevo-X", "MrAurevo")
# Plain characters only: the tag and the link end up in the commands the user copies.
_TAG_VERSION = re.compile(r"[A-Za-z0-9._-]*?v?([0-9]+(?:\.[0-9]+){0,2})")
_RELEASE_LINK = re.compile(
    r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9._-]+)/releases/"
    r"(?:tag/[A-Za-z0-9._-]+|download/[A-Za-z0-9._-]+/([A-Za-z0-9._-]+))"
)


@dataclass(frozen=True)
class ReleaseConfig:
    flatpak_id: str
    app_display_name: str
    asset_name: str
    version_file: Path
    installed_version_path: Path
    user_agent: str = "linux-flatpak-suite"
    release_repo: str = RELEASE_REPO


class ReleasesUnavailable(RuntimeError):
    """The releases page answered 404: repository private, renamed or without releases yet."""


def local_version(cfg: ReleaseConfig) -> str:
    for candidate in (cfg.version_file, cfg.installed_version_path):
        try:
            if candidate.is_file():
                text = candidate.read_text(encoding="utf-8").strip()
                if text:
                    return text
        except OSError:
            continue
    return "1.0.0"


def _http_json(url: str, user_agent: str, timeout: float = HTTP_TIMEOUT) -> object:
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": user_agent},
    )
    last_error: BaseException | None = None
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code in _TRANSIENT_HTTP and attempt < 1:
                time.sleep(0.4 * (attempt + 1))
                continue
            raise
    if last_error is None:
        raise urllib.error.URLError("GitHub release unavailable")
    raise last_error


def _tag_version(tag: str) -> str | None:
    match = _TAG_VERSION.fullmatch(tag)
    return match.group(1) if match else None


def _is_release_link(url: str, release_repo: str, asset_name: str | None = None) -> bool:
    """True for a release page (or the download of `asset_name`) of this repository, under either owner."""
    match = _RELEASE_LINK.fullmatch(url)
    if match is None:
        return False
    owner, name, asset = match.groups()
    return (
        owner.lower() in {known.lower() for known in RELEASE_OWNERS}
        and name == release_repo.rpartition("/")[2]
        and asset == asset_name
    )


def parse_latest_release(data: object, asset_name: str, release_repo: str) -> dict | None:
    """Pick the newest non-draft, non-prerelease release of `release_repo` that ships `asset_name`."""
    releases = data if isinstance(data, list) else [data] if isinstance(data, dict) else []
    best: dict | None = None
    for release in releases:
        if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
            continue
        tag_raw = str(release.get("tag_name") or "")
        version = _tag_version(tag_raw)
        if version is None:
            continue
        url = ""
        for asset in release.get("assets") or []:
            if isinstance(asset, dict) and asset.get("name") == asset_name:
                url = str(asset.get("browser_download_url") or "")
                break
        if not _is_release_link(url, release_repo, asset_name):
            continue
        page = str(release.get("html_url") or "")
        if best is None or _semver_gt(version, best["version"]):
            best = {
                "version": version,
                "tag": tag_raw,
                "flatpak_url": url,
                "html_url": page if _is_release_link(page, release_repo) else "",
            }
    return best


def fetch_latest(cfg: ReleaseConfig, *, raise_on_error: bool = False) -> dict | None:
    url = f"https://api.github.com/repos/{cfg.release_repo}/releases?per_page=100"
    try:
        data = _http_json(url, cfg.user_agent)
    except urllib.error.HTTPError as exc:
        if not raise_on_error:
            return None
        if exc.code == 404:
            raise ReleasesUnavailable(cfg.release_repo) from exc
        raise RuntimeError(f"GitHub release check failed: {exc}") from exc
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError, OSError, ValueError) as exc:
        if raise_on_error:
            raise RuntimeError(f"GitHub release check failed: {exc}") from exc
        return None
    return parse_latest_release(data, cfg.asset_name, cfg.release_repo)


def check_for_update(cfg: ReleaseConfig, *, raise_on_error: bool = False) -> dict | None:
    info = fetch_latest(cfg, raise_on_error=raise_on_error)
    if info is None:
        return None
    remote = str(info["version"])
    local = local_version(cfg)
    if _semver_gt(remote, local):
        return info
    return None


def _semver_gt(a: str, b: str) -> bool:
    def parts(v: str) -> list[int]:
        out: list[int] = []
        for chunk in v.split(".")[:3]:
            if chunk.isdigit():
                out.append(int(chunk))
            else:
                out.append(0)
        while len(out) < 3:
            out.append(0)
        return out

    pa, pb = parts(a), parts(b)
    for left, right in zip(pa, pb):
        if left > right:
            return True
        if left < right:
            return False
    return False


def format_update_dialog_commands(cfg: ReleaseConfig, info: dict) -> str:
    url = str(info.get("flatpak_url") or "")
    return (
        f"# {cfg.release_repo} ({info.get('tag', '')})\n"
        f"curl -fL -o {cfg.asset_name} {url}\n"
        f"flatpak install --user -y --reinstall ./{cfg.asset_name}\n"
        f"flatpak run {cfg.flatpak_id}"
    )


def format_update_dialog_body(cfg: ReleaseConfig, info: dict) -> str:
    return f"{cfg.app_display_name} {local_version(cfg)} → {info.get('version', '?')}"
