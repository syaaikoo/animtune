"""GTK4/libadwaita graphical interface for AnimTune."""

from __future__ import annotations

import sys
import threading

from . import detect, doctor, extension, helper_client, settings, systemd
from .constants import (
    APP_ID,
    APP_NAME,
    FACTOR_MAX,
    FACTOR_MIN,
    FACTOR_PRESETS,
)
from .systemd import DropinConfig

try:  # pragma: no cover - depends on host packages
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gdk, Gio, GLib, Gtk

    HAS_GTK = True
    GTK_ERROR: Exception | None = None
except Exception as exc:  # pragma: no cover
    HAS_GTK = False
    GTK_ERROR = exc
    Adw = Gdk = Gio = GLib = Gtk = None  # type: ignore[assignment]


if HAS_GTK:

    class AnimTuneWindow(Adw.ApplicationWindow):
        """Main window."""

        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.set_title(APP_NAME)
            self.set_default_size(720, 800)

            self._busy = False
            self._settings = None

            toolbar = Adw.ToolbarView()
            header = Adw.HeaderBar()
            toolbar.add_top_bar(header)
            self.set_content(toolbar)

            self._toast_overlay = Adw.ToastOverlay()
            toolbar.set_content(self._toast_overlay)

            root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            self._toast_overlay.set_child(root)

            self._banner = Adw.Banner()
            self._banner.set_revealed(False)
            root.append(self._banner)

            page = Adw.PreferencesPage()
            page.set_vexpand(True)
            root.append(page)

            self._build_status(page)
            self._build_speed(page)
            self._build_actions(page)
            self._build_diagnostics(page)

            self._refresh()

        # ------------------------------------------------------------------ UI
        def _status_row(self, title: str) -> tuple[Adw.ActionRow, Gtk.Label]:
            row = Adw.ActionRow(title=title)
            label = Gtk.Label(label="…")
            label.add_css_class("dim-label")
            row.add_suffix(label)
            return row, label

        def _build_status(self, page) -> None:
            group = Adw.PreferencesGroup(title="Status")
            page.add(group)

            self._gnome_row, self._gnome_label = self._status_row("GNOME Shell")
            self._renderer_row, self._renderer_label = self._status_row("Renderer")
            self._extension_row, self._extension_label = self._status_row("Extension")
            self._animations_row, self._animations_label = self._status_row("Animations")
            for row in (
                self._gnome_row,
                self._renderer_row,
                self._extension_row,
                self._animations_row,
            ):
                group.add(row)

        def _build_speed(self, page) -> None:
            group = Adw.PreferencesGroup(
                title="Kecepatan animasi",
                description=(
                    "1.0 = normal. Nilai di atas 1 memperlambat animasi; "
                    "nilai di bawah 1 mempercepat."
                ),
            )
            page.add(group)

            adjustment = Gtk.Adjustment(
                value=1.0,
                lower=FACTOR_MIN,
                upper=FACTOR_MAX,
                step_increment=0.5,
                page_increment=5.0,
                page_size=0,
            )
            self._factor_row = Adw.SpinRow(
                title="Slowdown factor",
                subtitle="Coba 7–10 di rendering software agar slow-motion terlihat halus.",
                adjustment=adjustment,
                digits=1,
                numeric=True,
            )
            group.add(self._factor_row)

            preset_row = Adw.ActionRow(title="Preset")
            preset_row.set_activatable(False)
            preset_row.set_title_lines(1)
            preset_box = Gtk.Box(
                orientation=Gtk.Orientation.HORIZONTAL, spacing=2
            )
            preset_box.set_halign(Gtk.Align.END)
            for preset in FACTOR_PRESETS:
                button = Gtk.Button(label=f"{preset:g}×")
                button.add_css_class("flat")
                button.set_valign(Gtk.Align.CENTER)
                button.set_tooltip_text(f"Set factor to {preset:g}")
                button.connect(
                    "clicked",
                    lambda _button, value=preset: self._factor_row.set_property(
                        "value", value
                    ),
                )
                preset_box.append(button)
            preset_row.add_suffix(preset_box)
            group.add(preset_row)

        def _action_row(
            self,
            title: str,
            subtitle: str,
            button_label: str,
            callback,
            suggested: bool = False,
        ) -> Adw.ActionRow:
            row = Adw.ActionRow(title=title, subtitle=subtitle)
            row.set_activatable(False)
            button = Gtk.Button(label=button_label)
            button.set_valign(Gtk.Align.CENTER)
            if suggested:
                button.add_css_class("suggested-action")
            button.connect("clicked", lambda _button: callback())
            row.add_suffix(button)
            return row

        def _build_actions(self, page) -> None:
            group = Adw.PreferencesGroup(title="Kontrol")
            page.add(group)

            self._force_row = Adw.SwitchRow(
                title="Paksa animasi",
                subtitle=(
                    "Tetap aktifkan animasi saat Mutter mendeteksi software "
                    "rendering, VNC, atau remote desktop."
                ),
            )
            group.add(self._force_row)

            thread_adjustment = Gtk.Adjustment(
                value=0,
                lower=0,
                upper=32,
                step_increment=1,
                page_increment=4,
                page_size=0,
            )
            self._threads_row = Adw.SpinRow(
                title="llvmpipe threads",
                subtitle="0 = otomatis. Dipakai saat menulis konfigurasi sistem.",
                adjustment=thread_adjustment,
                digits=0,
                numeric=True,
            )
            group.add(self._threads_row)

            group.add(
                self._action_row(
                    "Terapkan sekarang",
                    "Simpan ke GSettings dan terapkan live lewat extension.",
                    "Terapkan",
                    self._on_apply,
                    suggested=True,
                )
            )
            group.add(
                self._action_row(
                    "Konfigurasi sistem",
                    "Tulis systemd drop-in system-wide (butuh autentikasi admin).",
                    "Tulis",
                    self._on_apply_system,
                )
            )
            group.add(
                self._action_row(
                    "Extension GNOME Shell",
                    "Pasang ke direktori user lalu aktifkan.",
                    "Pasang",
                    self._on_install_extension,
                )
            )
            group.add(
                self._action_row(
                    "Reset",
                    "Kembalikan faktor ke 1.0, force off, dan thread 0.",
                    "Reset",
                    self._on_reset,
                )
            )

        def _build_diagnostics(self, page) -> None:
            group = Adw.PreferencesGroup(
                title="Diagnostik",
                description="Salin laporan ini saat melaporkan bug.",
            )
            page.add(group)
            group.add(
                self._action_row(
                    "Laporan sistem",
                    "GNOME, sesi, renderer, extension, dan konfigurasi.",
                    "Salin",
                    self._on_copy_report,
                )
            )

        # --------------------------------------------------------------- state
        def _refresh(self) -> None:
            report = detect.collect_status()
            renderer = report.get("renderer") or {}
            values = report.get("settings")
            state = report.get("extension_state") or "UNKNOWN"

            self._gnome_label.set_text(str(report.get("version") or "unknown"))
            hardware = renderer.get("hardware_accelerated")
            renderer_name = renderer.get("renderer") or "unknown"
            renderer_kind = (
                "hardware"
                if hardware is True
                else "software"
                if hardware is False
                else "unknown"
            )
            self._renderer_label.set_text(f"{renderer_name} ({renderer_kind})")
            self._extension_label.set_text(str(state))
            animations = report.get("animations_enabled")
            self._animations_label.set_text(
                "ya" if animations else ("tidak" if animations is False else "?")
            )

            self._settings = settings.get_optional_settings()
            if values:
                self._factor_row.set_property(
                    "value", float(values["slowdown_factor"])
                )
                self._force_row.set_property(
                    "active", bool(values["force_animations"])
                )
                self._threads_row.set_property(
                    "value", int(values["llvmpipe_threads"])
                )

            ready = state == "ENABLED" and values is not None
            self._banner.set_revealed(not ready)
            if not ready:
                if state == "NOT_INSTALLED":
                    self._banner.set_title(
                        "Extension belum terpasang — gunakan tombol Pasang, "
                        "lalu logout/login sekali."
                    )
                elif state == "DISABLED":
                    self._banner.set_title(
                        "Extension terpasang tapi nonaktif — aktifkan lewat "
                        "Extensions atau logout/login."
                    )
                elif state == "INSTALLED":
                    self._banner.set_title(
                        "Extension terpasang — logout/login sekali agar aktif."
                    )
                else:
                    self._banner.set_title(
                        "Schema GSettings belum siap — pasang ulang extension."
                    )

        # -------------------------------------------------------------- toasts
        def _toast(self, message: str) -> None:
            toast = Adw.Toast.new(message)
            toast.set_timeout(5)
            self._toast_overlay.add_toast(toast)

        # ------------------------------------------------------------- actions
        def _current_values(self) -> tuple[float, bool, int]:
            return (
                float(self._factor_row.get_property("value")),
                bool(self._force_row.get_property("active")),
                int(self._threads_row.get_property("value")),
            )

        def _on_apply(self) -> None:
            try:
                settings_obj = settings.get_optional_settings()
                if settings_obj is None:
                    self._toast("Schema belum terpasang. Pasang extension dulu.")
                    return
                factor, force, threads = self._current_values()
                settings.set_values(
                    factor=factor,
                    force=force,
                    threads=threads,
                    settings_obj=settings_obj,
                )
                if detect.extension_state() == "ENABLED":
                    self._toast("Diterapkan live.")
                else:
                    self._toast(
                        "Disimpan. Aktif setelah extension aktif / logout-login."
                    )
            except Exception as exc:
                self._toast(f"Gagal: {exc}")

        def _on_apply_system(self) -> None:
            if self._busy:
                return
            self._busy = True
            factor, force, threads = self._current_values()
            renderer = detect.detect_renderer()
            config = DropinConfig(
                factor=factor,
                force_animations=force,
                llvmpipe=not renderer.hardware_accelerated,
                threads=threads,
            )
            threading.Thread(
                target=self._system_worker, args=(config,), daemon=True
            ).start()

        def _system_worker(self, config: DropinConfig) -> None:
            try:
                proc = helper_client.apply_system(config, use_sudo=False)
            except Exception as exc:
                GLib.idle_add(self._system_failed, str(exc))
                return

            if proc.returncode == 0:
                systemd.daemon_reload()
                GLib.idle_add(
                    self._system_done,
                    "Konfigurasi sistem ditulis. Logout/login untuk menerapkan environment.",
                )
            else:
                message = (proc.stderr or proc.stdout or "aksi dibatalkan").strip()
                GLib.idle_add(self._system_failed, message)

        def _system_done(self, message: str) -> bool:
            self._busy = False
            self._toast(message)
            return False

        def _system_failed(self, message: str) -> bool:
            self._busy = False
            self._toast(f"Gagal: {message}")
            return False

        def _on_install_extension(self) -> None:
            if self._busy:
                return
            self._busy = True
            threading.Thread(target=self._install_worker, daemon=True).start()

        def _install_worker(self) -> None:
            try:
                path = extension.install_user()
            except Exception as exc:
                GLib.idle_add(self._install_failed, str(exc))
                return
            GLib.idle_add(self._install_done, str(path))

        def _install_done(self, path: str) -> bool:
            self._busy = False
            self._toast(
                "Extension terpasang. Logout/login sekali agar GNOME Shell memuatnya."
            )
            self._banner.set_revealed(True)
            self._banner.set_title(
                "Extension terpasang — logout/login sekali agar aktif."
            )
            return False

        def _install_failed(self, message: str) -> bool:
            self._busy = False
            self._toast(f"Gagal memasang extension: {message}")
            return False

        def _on_reset(self) -> None:
            try:
                settings_obj = settings.get_optional_settings()
                if settings_obj is not None:
                    settings.reset_values(settings_obj)
                self._factor_row.set_property("value", 1.0)
                self._force_row.set_property("active", False)
                self._threads_row.set_property("value", 0)
                self._toast("Direset ke default.")
            except Exception as exc:
                self._toast(f"Gagal reset: {exc}")

        def _on_copy_report(self) -> None:
            text = doctor.format_report(detect.collect_status())
            display = Gdk.Display.get_default()
            if display is None:
                self._toast("Clipboard tidak tersedia.")
                return
            display.get_clipboard().set(text)
            self._toast("Laporan diagnostik disalin ke clipboard.")

    class AnimTuneApp(Adw.Application):
        def __init__(self):
            super().__init__(
                application_id=APP_ID,
                flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
            )
            self._window = None
            self.connect("activate", self._on_activate)

        def _on_activate(self, _app) -> None:
            if self._window is None:
                self._window = AnimTuneWindow(application=self)
            self._window.present()


def main(argv: list[str] | None = None) -> int:
    if not HAS_GTK:  # pragma: no cover
        print(
            f"{APP_NAME}: GUI membutuhkan GTK4 + libadwaita: {GTK_ERROR}",
            file=sys.stderr,
        )
        return 1

    app = AnimTuneApp()
    return app.run(argv if argv is not None else sys.argv)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
