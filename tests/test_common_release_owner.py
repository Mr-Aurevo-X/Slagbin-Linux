# SPDX-License-Identifier: GPL-3.0-or-later
"""Updates work before and after the repository moves from Mr-Aurevo-X to MrAurevo (no network)."""
from __future__ import annotations

import email
import io
import json
import urllib.request
import urllib.response

import pytest

from core import updater as app_updater
from suite_common import updater

CFG = app_updater._CFG
OWNER, NAME = CFG.release_repo.split("/")
ASSET = CFG.asset_name
ASKED = f"https://api.github.com/repos/Mr-Aurevo-X/{NAME}/releases?per_page=100"
MOVED = "https://api.github.com/repositories/123456/releases?per_page=100"


def _asset_url(owner: str = "MrAurevo", tag: str = "v99.0.0") -> str:
    return f"https://github.com/{owner}/{NAME}/releases/download/{tag}/{ASSET}"


def _page(owner: str = "MrAurevo", tag: str = "v99.0.0") -> str:
    return f"https://github.com/{owner}/{NAME}/releases/tag/{tag}"


def _release(url: str, page: str = "", tag: str = "v99.0.0") -> dict:
    return {"tag_name": tag, "html_url": page, "assets": [{"name": ASSET, "browser_download_url": url}]}


def _parse(release: dict) -> dict | None:
    return updater.parse_latest_release([release], ASSET, CFG.release_repo)


class MovedRepository(urllib.request.HTTPSHandler):
    """api.github.com after a transfer: 301 to /repositories/<number>, then the releases."""

    def __init__(self) -> None:
        super().__init__()
        self.asked: list[str] = []

    def https_open(self, req):  # noqa: ANN001, ANN201
        self.asked.append(req.full_url)
        if req.full_url == MOVED:
            code, headers, body = 200, "", [_release(_asset_url(), _page())]
        else:
            code, headers, body = 301, f"Location: {MOVED}\n\n", {"message": "Moved Permanently"}
        answer = urllib.response.addinfourl(
            io.BytesIO(json.dumps(body).encode()), email.message_from_string(headers), req.full_url, code
        )
        answer.msg = "stub"
        return answer


def test_the_app_still_asks_the_first_owner() -> None:
    assert OWNER == "Mr-Aurevo-X"
    assert updater.RELEASE_OWNERS == ("Mr-Aurevo-X", "MrAurevo")


@pytest.mark.parametrize("owner", ["Mr-Aurevo-X", "MrAurevo", "mr-aurevo-x", "mraurevo"])
def test_both_owners_are_accepted(owner: str) -> None:
    info = _parse(_release(_asset_url(owner), _page(owner)))
    assert info is not None
    assert info["flatpak_url"] == _asset_url(owner)
    assert info["html_url"] == _page(owner)


BAD_PREFIXES = [
    f"https://github.com/mr-aurevo/{NAME}",
    f"https://github.com/mraurevox/{NAME}",
    f"https://github.com/Mr-Aurevo-X-evil/{NAME}",
    f"https://github.com/evil/{NAME}",
    f"https://github.com/evil/MrAurevo/{NAME}",
    f"https://github.com/MrAurevo/../evil/{NAME}",
    f"https://github.com.evil.example/MrAurevo/{NAME}",
    f"https://github.com@evil.example/MrAurevo/{NAME}",
    f"https://evil.example/github.com/MrAurevo/{NAME}",
    f"https://github.com:8443/MrAurevo/{NAME}",
    f"http://github.com/MrAurevo/{NAME}",
    "https://github.com/MrAurevo/linux-flatpak-releases",
    f"https://github.com/MrAurevo/{NAME}-evil",
    "https://github.com/MrAurevo",
]


@pytest.mark.parametrize("prefix", BAD_PREFIXES)
def test_other_addresses_are_refused(prefix: str) -> None:
    assert _parse(_release(f"{prefix}/releases/download/v99.0.0/{ASSET}")) is None
    info = _parse(_release(_asset_url(), f"{prefix}/releases/tag/v99.0.0"))
    assert info is not None and info["html_url"] == ""


@pytest.mark.parametrize(
    "url",
    [
        _asset_url().replace(ASSET, "other.flatpak"),
        _asset_url() + "?x=1",
        _asset_url() + "\n",
        _asset_url() + "; rm -rf x",
        _asset_url(tag="v1;id"),
        _asset_url(tag="$(id)"),
        _asset_url(tag="v1/x"),
    ],
)
def test_only_the_exact_asset_address_reaches_the_copied_command(url: str) -> None:
    assert _parse(_release(url)) is None


@pytest.mark.parametrize("tag", ["x\nid\nv99.0.0", "\nv99.0.0", "$(id)v99.0.0", "x;id v99.0.0"])
def test_a_tag_cannot_add_a_line_to_the_copied_command(tag: str) -> None:
    assert _parse(_release(_asset_url(), tag=tag)) is None


def test_redirect_after_the_move_is_followed(monkeypatch: pytest.MonkeyPatch) -> None:
    github = MovedRepository()
    opener = urllib.request.build_opener(github)

    def urlopen(req, timeout=None, context=None):  # noqa: ANN001, ANN202
        return opener.open(req, timeout=timeout)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    info = app_updater.check_for_update(raise_on_error=True)
    assert github.asked == [ASKED, MOVED]
    assert info is not None and info["version"] == "99.0.0"
    assert app_updater.format_update_dialog_commands(info).splitlines() == [
        f"# {CFG.release_repo} (v99.0.0)",
        f"curl -fL -o {ASSET} {_asset_url()}",
        f"flatpak install --user -y --reinstall ./{ASSET}",
        f"flatpak run {CFG.flatpak_id}",
    ]
