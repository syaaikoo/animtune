"""Command line interface for AnimTune."""

from __future__ import annotations

import argparse
import json
import sys

from . import detect, doctor, extension, helper_client, settings, systemd
from .constants import APP_NAME, FACTOR_DEFAULT, SYSTEMD_FILE, VERSION
from .systemd import DropinConfig
from .validation import ValidationError, validate_factor, validate_threads


def _error(message: str) -> None:
    print(f"{APP_NAME}: {message}", file=sys.stderr)


def _factor_from_args(args: argparse.Namespace) -> float:
    if args.factor is not None:
        return validate_factor(args.factor)
    values = settings.read_values_optional()
    if values:
        return float(values["slowdown_factor"])
    return FACTOR_DEFAULT


def _force_from_args(args: argparse.Namespace) -> bool:
    if args.force is not None:
        return bool(args.force)
    values = settings.read_values_optional()
    if values:
        return bool(values["force_animations"])
    return True


def _threads_for_system(args: argparse.Namespace, llvmpipe: bool) -> int:
    if args.threads is not None:
        return validate_threads(args.threads)
    if llvmpipe:
        return detect.detect_renderer().recommended_threads
    return 0


def _wants_llvmpipe(args: argparse.Namespace) -> bool:
    if args.llvmpipe is not None:
        return bool(args.llvmpipe)
    return not detect.detect_renderer().hardware_accelerated


def cmd_status(args: argparse.Namespace) -> int:
    report = detect.collect_status()
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True, default=str))
    else:
        print(doctor.format_report(report))
    return 0


def cmd_set(args: argparse.Namespace) -> int:
    factor = validate_factor(args.factor)
    threads = validate_threads(args.threads) if args.threads is not None else None

    schema_ok = False
    settings_obj = settings.get_optional_settings()
    if settings_obj is not None:
        settings.set_values(
            factor=factor,
            force=args.force,
            threads=threads,
            settings_obj=settings_obj,
        )
        schema_ok = True
        force_text = "tidak diubah" if args.force is None else str(bool(args.force)).lower()
        print(f"Setting live disimpan: faktor={factor:g}, force={force_text}")
    else:
        _error(
            "Schema GSettings belum terpasang; setting live dilewati. "
            "Jalankan `animtune install-extension` terlebih dahulu."
        )

    if args.system:
        llvmpipe = _wants_llvmpipe(args)
        force = args.force if args.force is not None else True
        config = DropinConfig(
            factor=factor,
            force_animations=force,
            llvmpipe=llvmpipe,
            threads=_threads_for_system(args, llvmpipe),
        )
        proc = helper_client.apply_system(config, use_sudo=args.sudo)
        if proc.returncode != 0:
            _error(proc.stderr.strip() or "gagal menulis konfigurasi sistem")
            return proc.returncode or 1
        systemd.daemon_reload()
        print(f"Konfigurasi sistem ditulis ke {SYSTEMD_FILE}")

    if not schema_ok and not args.system:
        return 1
    return 0


def cmd_force(args: argparse.Namespace) -> int:
    value = args.value == "on"
    settings.set_values(force=value)
    print(f"Force animations: {'on' if value else 'off'}")
    return 0


def cmd_apply_system(args: argparse.Namespace) -> int:
    factor = _factor_from_args(args)
    force = _force_from_args(args)
    llvmpipe = _wants_llvmpipe(args)
    config = DropinConfig(
        factor=factor,
        force_animations=force,
        llvmpipe=llvmpipe,
        threads=_threads_for_system(args, llvmpipe),
    )
    proc = helper_client.apply_system(config, use_sudo=args.sudo)
    if proc.returncode != 0:
        _error(proc.stderr.strip() or "gagal menulis konfigurasi sistem")
        return proc.returncode or 1
    systemd.daemon_reload()
    print(f"Konfigurasi sistem ditulis ke {SYSTEMD_FILE}")
    print("Logout/login diperlukan agar environment baru dipakai GNOME Shell.")
    return 0


def cmd_remove_system(args: argparse.Namespace) -> int:
    proc = helper_client.remove_system(use_sudo=args.sudo)
    if proc.returncode != 0:
        _error(proc.stderr.strip() or "gagal menghapus konfigurasi sistem")
        return proc.returncode or 1
    systemd.daemon_reload()
    print(f"Drop-in sistem dihapus: {SYSTEMD_FILE}")
    return 0


def cmd_install_extension(args: argparse.Namespace) -> int:
    if args.system:
        proc = extension.install_system(use_sudo=args.sudo)
        if proc.returncode != 0:
            _error(proc.stderr.strip() or "gagal memasang extension sistem")
            return proc.returncode or 1
        print("Extension terpasang secara sistem.")
    else:
        path = extension.install_user()
        print(f"Extension terpasang di {path}")

    print("Logout/login sekali agar GNOME Shell memuat extension dan schema baru.")
    return 0


def cmd_remove_extension(args: argparse.Namespace) -> int:
    if args.system:
        proc = extension.remove_system(use_sudo=args.sudo)
        if proc.returncode != 0:
            _error(proc.stderr.strip() or "gagal menghapus extension sistem")
            return proc.returncode or 1
        print("Extension sistem dihapus.")
    else:
        extension.remove_user()
        print("Extension user dihapus.")
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    settings_obj = settings.get_optional_settings()
    if settings_obj is not None:
        settings.reset_values(settings_obj)
        print("Setting live direset (faktor 1.0, force off, thread 0).")
    if args.system:
        return cmd_remove_system(args)
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    report = doctor.build_report()
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True, default=str))
    else:
        print(doctor.format_report(report))
    return 0


def cmd_version(args: argparse.Namespace) -> int:
    print(f"{APP_NAME} {VERSION}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="animtune",
        description="Atur kecepatan animasi GNOME Shell, termasuk tanpa GPU 3D.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {VERSION}"
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    status_parser = subparsers.add_parser("status", help="tampilkan status sistem")
    status_parser.add_argument("--json", action="store_true")
    status_parser.set_defaults(func=cmd_status)

    set_parser = subparsers.add_parser(
        "set", help="atur slowdown factor (live + opsional sistem)"
    )
    set_parser.add_argument("factor", type=float, help="0.1 = cepat, 1 = normal, 10 = lambat")
    set_parser.add_argument(
        "--force",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="paksa animasi tetap aktif",
    )
    set_parser.add_argument("--threads", type=int, default=None)
    set_parser.add_argument(
        "--llvmpipe",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="tulis tuning llvmpipe ke drop-in sistem",
    )
    set_parser.add_argument("--system", action="store_true", help="tulis drop-in systemd (butuh admin)")
    set_parser.add_argument("--sudo", action="store_true", help="pakai sudo, bukan pkexec")
    set_parser.set_defaults(func=cmd_set)

    force_parser = subparsers.add_parser("force", help="paksa animasi on/off")
    force_parser.add_argument("value", choices=("on", "off"))
    force_parser.set_defaults(func=cmd_force)

    apply_parser = subparsers.add_parser(
        "apply-system", help="tulis konfigurasi systemd system-wide"
    )
    apply_parser.add_argument("--factor", type=float, default=None)
    apply_parser.add_argument(
        "--force", action=argparse.BooleanOptionalAction, default=None
    )
    apply_parser.add_argument("--threads", type=int, default=None)
    apply_parser.add_argument(
        "--llvmpipe", action=argparse.BooleanOptionalAction, default=None
    )
    apply_parser.add_argument("--sudo", action="store_true")
    apply_parser.set_defaults(func=cmd_apply_system)

    remove_system_parser = subparsers.add_parser(
        "remove-system", help="hapus drop-in systemd"
    )
    remove_system_parser.add_argument("--sudo", action="store_true")
    remove_system_parser.set_defaults(func=cmd_remove_system)

    install_ext_parser = subparsers.add_parser(
        "install-extension", help="pasang GNOME Shell extension"
    )
    install_ext_parser.add_argument("--system", action="store_true")
    install_ext_parser.add_argument("--sudo", action="store_true")
    install_ext_parser.set_defaults(func=cmd_install_extension)

    remove_ext_parser = subparsers.add_parser(
        "remove-extension", help="hapus GNOME Shell extension"
    )
    remove_ext_parser.add_argument("--system", action="store_true")
    remove_ext_parser.add_argument("--sudo", action="store_true")
    remove_ext_parser.set_defaults(func=cmd_remove_extension)

    reset_parser = subparsers.add_parser("reset", help="kembalikan ke default")
    reset_parser.add_argument("--system", action="store_true")
    reset_parser.add_argument("--sudo", action="store_true")
    reset_parser.set_defaults(func=cmd_reset)

    doctor_parser = subparsers.add_parser("doctor", help="diagnostik lengkap")
    doctor_parser.add_argument("--json", action="store_true")
    doctor_parser.set_defaults(func=cmd_doctor)

    version_parser = subparsers.add_parser("version", help="tampilkan versi")
    version_parser.set_defaults(func=cmd_version)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return args.func(args)
    except settings.SettingsError as exc:
        _error(str(exc))
        return 1
    except ValidationError as exc:
        _error(str(exc))
        return 2
    except (
        extension.ExtensionError,
        helper_client.HelperError,
        FileNotFoundError,
        RuntimeError,
    ) as exc:
        _error(str(exc))
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
