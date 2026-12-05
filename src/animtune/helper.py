"""Privileged helper for system-wide AnimTune operations.

This module is intentionally small and stdlib-only (apart from other
stdlib-only AnimTune modules).  It is executed through pkexec/sudo and
only ever writes to fixed, validated paths.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

from .constants import (
    SYSTEMD_FILE,
    SYSTEM_DATA_DIR,
    SYSTEM_EXTENSION_DIR,
    SYSTEM_SCHEMA_DIR,
)
from .systemd import DropinConfig, build_dropin, read_dropin, write_atomic
from .validation import (
    ValidationError,
    parse_bool,
    validate_factor,
    validate_threads,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="animtune-helper",
        description="Privileged helper for AnimTune (run via pkexec/sudo).",
    )
    subparsers = parser.add_subparsers(dest="action", required=True)

    apply_parser = subparsers.add_parser("apply", help="write the systemd drop-in")
    apply_parser.add_argument("--factor", required=True, type=float)
    apply_parser.add_argument("--force", default="true", type=parse_bool)
    apply_parser.add_argument("--llvmpipe", default="false", type=parse_bool)
    apply_parser.add_argument("--threads", default=0, type=int)

    subparsers.add_parser("remove", help="remove the systemd drop-in")

    # The source is deliberately not user selectable: the helper only ever
    # copies the extension shipped by the package, never an arbitrary path.
    subparsers.add_parser(
        "install-extension", help="install the packaged extension system-wide"
    )

    subparsers.add_parser(
        "remove-extension", help="remove the system-wide extension"
    )
    subparsers.add_parser("status", help="print helper status as JSON")

    return parser


def _require_root() -> None:
    if os.geteuid() != 0:
        raise PermissionError(
            "Helper harus dijalankan sebagai root melalui pkexec atau sudo."
        )


def _apply(args: argparse.Namespace) -> dict[str, object]:
    _require_root()
    config = DropinConfig(
        factor=validate_factor(args.factor),
        force_animations=args.force,
        llvmpipe=args.llvmpipe,
        threads=validate_threads(args.threads),
    )
    write_atomic(SYSTEMD_FILE, build_dropin(config), mode=0o644)
    return {
        "ok": True,
        "path": str(SYSTEMD_FILE),
        "config": {
            "factor": config.factor,
            "force_animations": config.force_animations,
            "llvmpipe": config.llvmpipe,
            "threads": config.threads,
        },
    }


def _remove() -> dict[str, object]:
    _require_root()
    removed = False
    try:
        SYSTEMD_FILE.unlink()
        removed = True
    except FileNotFoundError:
        pass
    return {"ok": True, "path": str(SYSTEMD_FILE), "removed": removed}


def _install_extension() -> dict[str, object]:
    _require_root()
    src = (SYSTEM_DATA_DIR / "extension").resolve()
    if not (src / "metadata.json").is_file():
        raise ValidationError(
            "Paket AnimTune tidak menyertakan extension "
            f"(tidak ada {src / 'metadata.json'})."
        )
    if not (src / "extension.js").is_file():
        raise ValidationError(
            f"Paket AnimTune tidak menyertakan {src / 'extension.js'}."
        )

    if SYSTEM_EXTENSION_DIR.exists():
        shutil.rmtree(SYSTEM_EXTENSION_DIR)
    SYSTEM_EXTENSION_DIR.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, SYSTEM_EXTENSION_DIR)

    schema_source = src / "schemas"
    if schema_source.is_dir():
        SYSTEM_SCHEMA_DIR.mkdir(parents=True, exist_ok=True)
        for schema in schema_source.glob("*.xml"):
            shutil.copy2(schema, SYSTEM_SCHEMA_DIR / schema.name)
        subprocess.run(
            ["glib-compile-schemas", str(SYSTEM_SCHEMA_DIR)],
            check=True,
            capture_output=True,
            text=True,
        )

        # Extension.getSettings() reads schemas/gschemas.compiled from the
        # extension directory when a schemas/ subfolder is present.
        extension_schema_dir = SYSTEM_EXTENSION_DIR / "schemas"
        if extension_schema_dir.is_dir():
            subprocess.run(
                ["glib-compile-schemas", str(extension_schema_dir)],
                check=True,
                capture_output=True,
                text=True,
            )

    return {"ok": True, "path": str(SYSTEM_EXTENSION_DIR)}


def _remove_extension() -> dict[str, object]:
    _require_root()
    removed = False
    if SYSTEM_EXTENSION_DIR.exists():
        shutil.rmtree(SYSTEM_EXTENSION_DIR)
        removed = True
    return {"ok": True, "path": str(SYSTEM_EXTENSION_DIR), "removed": removed}


def _status() -> dict[str, object]:
    return {
        "ok": True,
        "dropin": read_dropin(SYSTEMD_FILE),
        "dropin_path": str(SYSTEMD_FILE),
        "extension_installed": (SYSTEM_EXTENSION_DIR / "metadata.json").is_file(),
        "extension_path": str(SYSTEM_EXTENSION_DIR),
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.action == "apply":
            result = _apply(args)
        elif args.action == "remove":
            result = _remove()
        elif args.action == "install-extension":
            result = _install_extension()
        elif args.action == "remove-extension":
            result = _remove_extension()
        elif args.action == "status":
            result = _status()
        else:  # pragma: no cover - argparse prevents this
            parser.error(f"Aksi tidak dikenal: {args.action}")
            return 2
    except (ValidationError, PermissionError, OSError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0
