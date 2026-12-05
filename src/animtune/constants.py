"""Shared constants for AnimTune."""

from pathlib import Path

from . import __version__

APP_ID = "io.github.syaaikoo.AnimTune"
APP_NAME = "AnimTune"
SCHEMA_ID = APP_ID
EXTENSION_UUID = "animtune@syaaikoo.github.io"
VERSION = __version__

FACTOR_MIN = 0.1
FACTOR_MAX = 50.0
FACTOR_DEFAULT = 1.0
FACTOR_PRESETS = (0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0)

SYSTEMD_DIR = Path("/etc/systemd/user/org.gnome.Shell@.service.d")
SYSTEMD_FILE = SYSTEMD_DIR / "zz-animtune.conf"
SYSTEMD_UNIT = "org.gnome.Shell@.service"

SYSTEM_EXTENSION_DIR = Path("/usr/share/gnome-shell/extensions") / EXTENSION_UUID
SYSTEM_SCHEMA_DIR = Path("/usr/share/glib-2.0/schemas")
SYSTEM_HELPER = Path("/usr/libexec/animtune-helper")
SYSTEM_DATA_DIR = Path("/usr/share/animtune")

USER_EXTENSION_DIR = (
    Path.home() / ".local/share/gnome-shell/extensions" / EXTENSION_UUID
)
USER_SCHEMA_DIR = Path.home() / ".local/share/glib-2.0/schemas"

GSETTINGS_SCHEMA_FILE = f"{SCHEMA_ID}.gschema.xml"
