"""GSettings access for AnimTune.

The GUI and the GNOME Shell extension share one schema.  Changing a
GSettings key is enough to trigger the extension live; no custom D-Bus
service is required.
"""

from __future__ import annotations

from pathlib import Path

from .constants import SCHEMA_ID, USER_SCHEMA_DIR
from .validation import validate_factor, validate_threads


class SettingsError(RuntimeError):
    """Raised when PyGObject or the AnimTune schema is unavailable."""


def _gio():
    try:
        from gi.repository import Gio
    except (ImportError, ValueError) as exc:  # pragma: no cover - depends on host
        raise SettingsError(
            "PyGObject (python3-gi) belum terpasang. "
            "Di Ubuntu: sudo apt install python3-gi"
        ) from exc
    return Gio


def _repo_schema_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "extension" / "schemas"


def _schema_source():
    Gio = _gio()
    default = Gio.SettingsSchemaSource.get_default()

    if default is not None and default.lookup(SCHEMA_ID, True) is not None:
        return default

    # Development / user-local installation.
    for directory in (USER_SCHEMA_DIR, _repo_schema_dir()):
        if not (directory / "gschemas.compiled").exists():
            continue
        try:
            source = Gio.SettingsSchemaSource.new_from_directory(
                str(directory), default, False
            )
        except Exception:
            continue
        if source.lookup(SCHEMA_ID, True) is not None:
            return source

    raise SettingsError(
        f"Schema GSettings {SCHEMA_ID} belum terpasang. "
        "Jalankan `animtune install-extension` terlebih dahulu."
    )


def get_settings():
    """Return the shared GSettings object."""
    Gio = _gio()
    source = _schema_source()
    schema = source.lookup(SCHEMA_ID, True)
    if schema is None:
        raise SettingsError(f"Schema {SCHEMA_ID} tidak ditemukan.")
    return Gio.Settings.new_full(schema, None, None)


def get_optional_settings():
    """Return settings, or None when the schema is not installed yet."""
    try:
        return get_settings()
    except SettingsError:
        return None


def read_values(settings_obj=None) -> dict[str, object]:
    settings_obj = settings_obj or get_settings()
    return {
        "slowdown_factor": settings_obj.get_double("slowdown-factor"),
        "force_animations": settings_obj.get_boolean("force-animations"),
        "llvmpipe_threads": settings_obj.get_int("llvmpipe-threads"),
    }


def read_values_optional() -> dict[str, object] | None:
    settings_obj = get_optional_settings()
    if settings_obj is None:
        return None
    try:
        return read_values(settings_obj)
    except Exception:
        return None


def set_values(
    factor: float | None = None,
    force: bool | None = None,
    threads: int | None = None,
    settings_obj=None,
) -> None:
    settings_obj = settings_obj or get_settings()

    if factor is not None:
        settings_obj.set_double("slowdown-factor", validate_factor(factor))
    if force is not None:
        settings_obj.set_boolean("force-animations", bool(force))
    if threads is not None:
        settings_obj.set_int("llvmpipe-threads", validate_threads(threads))

    settings_obj.sync()


def reset_values(settings_obj=None) -> None:
    set_values(
        factor=1.0,
        force=False,
        threads=0,
        settings_obj=settings_obj,
    )
