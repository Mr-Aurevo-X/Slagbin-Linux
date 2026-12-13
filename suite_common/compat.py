# SPDX-License-Identifier: GPL-3.0-or-later
"""GTK 4.6 / libadwaita fallbacks."""

from __future__ import annotations

import re
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from gi.repository import Adw, Gio, GLib, Gtk


_HOST_FLATPAK = Path("/usr/bin/flatpak")
_HOST_FLATPAK_SPAWN = Path("/usr/bin/flatpak-spawn")
_SUITE_LAUNCH_BIN = Path("/app/bin/mraurevox-suite-launch")


def _flatpak_bin() -> str:
    if _HOST_FLATPAK.is_file():
        return str(_HOST_FLATPAK)
    return "flatpak"


def _flatpak_run_argv(app_id: str) -> list[str]:
    return [_flatpak_bin(), "run", "--user", app_id]


_APP_ID = re.compile(r"^io\.github\.mraurevox\.[a-z][a-z0-9_]*$")


def _flatpak_info_argv(app_id: str) -> list[str]:
    if Path("/.flatpak-info").exists():
        # The sandbox has no flatpak binary: ask the host.
        return [str(_HOST_FLATPAK_SPAWN), "--host", "flatpak", "info", "--user", app_id]
    return [_flatpak_bin(), "info", "--user", app_id]


def _flatpak_installed(app_id: str) -> bool:
    try:
        result = subprocess.run(
            _flatpak_info_argv(app_id),
            capture_output=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def _launch_argv(app_id: str) -> list[str] | None:
    inside_sandbox = Path("/.flatpak-info").exists()
    if inside_sandbox:
        if _SUITE_LAUNCH_BIN.is_file():
            return [str(_SUITE_LAUNCH_BIN), app_id]
        if not _HOST_FLATPAK_SPAWN.is_file():
            return None
        return [str(_HOST_FLATPAK_SPAWN), "--host", *_flatpak_run_argv(app_id)]
    return _flatpak_run_argv(app_id)


def _spawn_in_thread(argv: list[str], on_error: Callable[[str], None] | None = None) -> bool:
    def worker() -> None:
        try:
            proc = subprocess.Popen(  # noqa: S603
                argv,
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
        except OSError as exc:
            if on_error is not None:
                GLib.idle_add(on_error, str(exc))
            return

        for _ in range(30):
            code = proc.poll()
            if code is None:
                GLib.usleep(100_000)
                continue
            if code != 0:
                detail = ""
                if proc.stderr is not None:
                    detail = proc.stderr.read().decode("utf-8", errors="replace").strip()
                message = detail or f"Command exited with code {code}"
                if on_error is not None:
                    GLib.idle_add(on_error, message)
            return

    try:
        threading.Thread(target=worker, daemon=True).start()
    except RuntimeError:
        return False
    return True


def launch_flatpak_app(
    app_id: str,
    *,
    on_error: Callable[[str], None] | None = None,
) -> bool:
    """Launch another suite Flatpak app (from the sandbox or a dev checkout).

    The "is it installed?" probe and the launch run in a worker thread, so the
    GTK main loop never blocks; errors come back through on_error on the main loop.
    """
    if not _APP_ID.match(app_id):
        if on_error is not None:
            on_error(f"Not a suite app id: {app_id}")
        return False
    argv = _launch_argv(app_id)
    if argv is None:
        if on_error is not None:
            on_error("flatpak-spawn is not available inside this sandbox.")
        return False

    def worker() -> None:
        if not _flatpak_installed(app_id):
            if on_error is not None:
                GLib.idle_add(
                    on_error,
                    f"App not installed: {app_id}\n"
                    f"Try: flatpak install --user mraurevox-local {app_id}",
                )
            return
        _spawn_in_thread(argv, on_error=on_error)

    try:
        threading.Thread(target=worker, daemon=True).start()
    except RuntimeError:
        return False
    return True


def launch_flatpak_app_idle(
    app_id: str,
    on_failure: Callable[[str], None] | None = None,
) -> None:
    """Queue a Flatpak launch on the GLib main loop (safe from GTK signal handlers)."""

    def _run() -> bool:
        if on_failure is None:
            launch_flatpak_app(app_id)
            return False

        def report(detail: str) -> None:
            on_failure(detail)

        if not launch_flatpak_app(app_id, on_error=report):
            return False
        return False

    GLib.idle_add(_run)


def open_external_uri(uri: str) -> None:
    try:
        Gio.AppInfo.launch_default_for_uri(uri, None)
    except GLib.Error:
        show = getattr(Gtk, "show_uri", None)
        if callable(show):
            show(None, uri, 0)


def set_bin_child(widget: Gtk.Widget, child: Gtk.Widget) -> None:
    for name in ("set_content", "set_child"):
        fn = getattr(widget, name, None)
        if callable(fn):
            fn(child)
            return
    raise RuntimeError("ni set_content ni set_child")


def present_alert(
    parent: Gtk.Window,
    heading: str,
    body: str,
    responses: list[tuple[str, str]],
    *,
    suggested: str | None = None,
    destructive: str | None = None,
    on_response: Callable[[str], None] | None = None,
) -> None:
    alert_cls = getattr(Adw, "AlertDialog", None)
    if alert_cls is not None:
        dialog = alert_cls(heading=heading, body=body)
        for key, label in responses:
            dialog.add_response(key, label)
        if suggested:
            appearance = getattr(Adw, "ResponseAppearance", None)
            if appearance is not None:
                dialog.set_response_appearance(suggested, appearance.SUGGESTED)
        if destructive:
            appearance = getattr(Adw, "ResponseAppearance", None)
            if appearance is not None:
                dialog.set_response_appearance(destructive, appearance.DESTRUCTIVE)
        close_response = responses[0][0] if responses else None
        if close_response and hasattr(dialog, "set_close_response"):
            dialog.set_close_response(close_response)
            dialog.set_default_response(close_response)

        def on_adw(_d: Any, response: str) -> None:
            if on_response is not None:
                on_response(response)

        if on_response is not None:
            dialog.connect("response", on_adw)
        dialog.present(parent)
        return

    dialog = Gtk.MessageDialog(
        transient_for=parent,
        modal=True,
        message_type=Gtk.MessageType.INFO,
        buttons=Gtk.ButtonsType.NONE,
        text=heading,
    )
    try:
        dialog.set_property("secondary-text", body)
    except (TypeError, GLib.Error):
        extra = Gtk.Label(label=body, wrap=True, xalign=0)
        dialog.get_content_area().append(extra)
    ids: dict[int, str] = {}
    for index, (key, label) in enumerate(responses):
        code = 100 + index
        dialog.add_button(label, code)
        ids[code] = key

    def on_gtk(_d: Gtk.MessageDialog, response: int) -> None:
        dialog.destroy()
        if on_response is not None:
            on_response(ids.get(int(response), "close"))

    dialog.connect("response", on_gtk)
    dialog.present()


def confirm_destructive(
    parent: Gtk.Window,
    heading: str,
    body: str,
    confirm_label: str,
    on_confirm: Callable[[], None],
    *,
    cancel_label: str = "Annuler / Cancel",
) -> None:
    """Ask before an irreversible action; Escape / close = cancel."""

    def on_response(response: str) -> None:
        if response == "confirm":
            on_confirm()

    present_alert(
        parent,
        heading,
        body,
        [("cancel", cancel_label), ("confirm", confirm_label)],
        destructive="confirm",
        on_response=on_response,
    )


def _file_dialog_available() -> bool:
    return hasattr(Gtk, "FileDialog")


def open_file(window: Gtk.Window, on_path: Callable[[Path], None]) -> None:
    if _file_dialog_available():
        dialog = Gtk.FileDialog()

        def finish(d: Any, result: Gio.AsyncResult) -> None:
            try:
                handle = d.open_finish(result)
            except GLib.Error:
                return
            if handle is None or not handle.get_path():
                return
            on_path(Path(handle.get_path()))

        dialog.open(window, None, finish)
        return
    native = Gtk.FileChooserNative.new("", window, Gtk.FileChooserAction.OPEN, None, None)

    def on_resp(dlg: Gtk.FileChooserNative, response: int) -> None:
        if int(response) == int(Gtk.ResponseType.ACCEPT):
            handle = dlg.get_file()
            if handle is not None and handle.get_path():
                on_path(Path(handle.get_path()))
        dlg.destroy()

    native.connect("response", on_resp)
    native.show()


def select_folder(window: Gtk.Window, on_path: Callable[[Path], None]) -> None:
    if _file_dialog_available():
        dialog = Gtk.FileDialog()

        def finish(d: Any, result: Gio.AsyncResult) -> None:
            try:
                folder = d.select_folder_finish(result)
            except GLib.Error:
                return
            if folder is None or not folder.get_path():
                return
            on_path(Path(folder.get_path()))

        dialog.select_folder(window, None, finish)
        return
    native = Gtk.FileChooserNative.new("", window, Gtk.FileChooserAction.SELECT_FOLDER, None, None)

    def on_resp(dlg: Gtk.FileChooserNative, response: int) -> None:
        if int(response) == int(Gtk.ResponseType.ACCEPT):
            handle = dlg.get_file()
            if handle is not None and handle.get_path():
                on_path(Path(handle.get_path()))
        dlg.destroy()

    native.connect("response", on_resp)
    native.show()
