"""Install, enable and remove the AnimTune GNOME Shell extension."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from . import detect, helper_client
from .constants import (
    EXTENSION_UUID,
    GSETTINGS_SCHEMA_FILE,
    SYSTEM_DATA_DIR,
    SYSTEM_EXTENSION_DIR,
    USER_EXTENSION_DIR,
    USER_SCHEMA_DIR,
)


class ExtensionError(RuntimeError):
    """Raised when the extension cannot be installed or enabled."""


def _repo_extension_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "extension"


def source_dir() -> Path:
    """Find the extension source tree (installed package or repo checkout)."""
    candidates = [
        SYSTEM_DATA_DIR / "extension",
        SYSTEM_EXTENSION_DIR,
        _repo_extension_dir(),
    ]
    for candidate in candidates:
        if (candidate / "metadata.json").is_file():
            return candidate
    raise ExtensionError("Sumber extension AnimTune tidak ditemukan.")


def is_installed_user() -> bool:
    return (USER_EXTENSION_DIR / "metadata.json").is_file()


def is_installed_system() -> bool:
    return (SYSTEM_EXTENSION_DIR / "metadata.json").is_file()


def _compile_schema_dir(directory: Path) -> None:
    """Compile *.gschema.xml in *directory* into gschemas.compiled."""
    try:
        subprocess.run(
            ["glib-compile-schemas", str(directory)],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise ExtensionError("glib-compile-schemas tidak ditemukan.") from exc
    except subprocess.CalledProcessError as exc:
        raise ExtensionError(
            f"Gagal mengompilasi schema di {directory}: {exc.stderr or exc.stdout}"
        ) from exc


def _compile_user_schema() -> None:
    USER_SCHEMA_DIR.mkdir(parents=True, exist_ok=True)
    schema_dir = source_dir() / "schemas"
    for schema in schema_dir.glob("*.xml"):
        shutil.copy2(schema, USER_SCHEMA_DIR / schema.name)

    # The GUI/CLI read from the normal user schema location.
    _compile_schema_dir(USER_SCHEMA_DIR)

    # GNOME Shell's Extension.getSettings() looks for schemas/gschemas.compiled
    # *inside the extension directory* when a schemas/ subfolder exists.
    extension_schema_dir = USER_EXTENSION_DIR / "schemas"
    if extension_schema_dir.is_dir():
        _compile_schema_dir(extension_schema_dir)


def _update_enabled_extensions(enable: bool) -> None:
    try:
        from gi.repository import Gio

        settings = Gio.Settings.new("org.gnome.shell")
        current = list(settings.get_strv("enabled-extensions"))
        if enable and EXTENSION_UUID not in current:
            current.append(EXTENSION_UUID)
            settings.set_strv("enabled-extensions", current)
            settings.sync()
        elif not enable and EXTENSION_UUID in current:
            current.remove(EXTENSION_UUID)
            settings.set_strv("enabled-extensions", current)
            settings.sync()
    except Exception:
        pass

    command = "enable" if enable else "disable"
    subprocess.run(
        ["gnome-extensions", command, EXTENSION_UUID],
        check=False,
        capture_output=True,
        text=True,
    )


def enable_user() -> None:
    _update_enabled_extensions(True)


def disable_user() -> None:
    _update_enabled_extensions(False)


def install_user() -> Path:
    """Copy the extension to the user directory and enable it."""
    source = source_dir()
    if USER_EXTENSION_DIR.exists():
        shutil.rmtree(USER_EXTENSION_DIR)
    USER_EXTENSION_DIR.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, USER_EXTENSION_DIR)
    _compile_user_schema()
    enable_user()
    return USER_EXTENSION_DIR


def remove_user() -> None:
    disable_user()
    if USER_EXTENSION_DIR.exists():
        shutil.rmtree(USER_EXTENSION_DIR)

    schema_file = USER_SCHEMA_DIR / GSETTINGS_SCHEMA_FILE
    if schema_file.exists():
        schema_file.unlink()
    if USER_SCHEMA_DIR.exists():
        subprocess.run(
            ["glib-compile-schemas", str(USER_SCHEMA_DIR)],
            check=False,
            capture_output=True,
            text=True,
        )


def install_system(use_sudo: bool = False) -> subprocess.CompletedProcess[str]:
    # The helper installs the packaged copy from /usr/share/animtune/extension.
    # System-wide installs are meant for .deb users; development checkouts
    # should use install_user() instead.
    return helper_client.install_extension_system(use_sudo=use_sudo)


def remove_system(use_sudo: bool = False) -> subprocess.CompletedProcess[str]:
    return helper_client.remove_extension_system(use_sudo=use_sudo)


def status() -> dict[str, object]:
    return {
        "uuid": EXTENSION_UUID,
        "user_installed": is_installed_user(),
        "system_installed": is_installed_system(),
        "state": detect.extension_state(),
        "user_path": str(USER_EXTENSION_DIR),
        "system_path": str(SYSTEM_EXTENSION_DIR),
    }
