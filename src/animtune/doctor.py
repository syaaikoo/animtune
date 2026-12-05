"""Human-readable diagnostics for AnimTune."""

from __future__ import annotations

from .constants import APP_NAME, SYSTEMD_FILE, VERSION


def _yn(value: object) -> str:
    if value is True:
        return "ya"
    if value is False:
        return "tidak"
    return "?"


def build_report() -> dict[str, object]:
    from . import detect

    return detect.collect_status()


def format_report(report: dict[str, object]) -> str:
    renderer = report.get("renderer") or {}
    renderer_name = renderer.get("renderer") or "unknown"
    hardware = renderer.get("hardware_accelerated")
    renderer_kind = (
        "hardware" if hardware is True else "software" if hardware is False else "unknown"
    )
    settings_values = report.get("settings")
    extension_state = report.get("extension_state") or "UNKNOWN"
    dropin = report.get("system_dropin")
    runtime = report.get("shell_runtime") or {}
    other_dropins = [
        name
        for name in report.get("system_dropin_files", [])
        if name != SYSTEMD_FILE.name
    ]

    lines = [
        f"{APP_NAME} {VERSION} — diagnostik",
        "",
        f"GNOME Shell        : {report.get('version') or 'tidak terdeteksi'}",
        f"Sesi               : {report.get('session_type') or 'unknown'}",
        f"Renderer           : {renderer_name} ({renderer_kind})",
        f"Render node        : {', '.join(renderer.get('render_nodes') or []) or 'tidak ada'}",
        f"CPU thread         : {renderer.get('cpu_threads', '?')}",
        f"Flag --force-anim. : {_yn(report.get('force_flag_supported'))}",
        f"Env Shell factor   : {runtime.get('slowdown_factor_env') or '-'}",
        f"Shell --force      : {_yn(runtime.get('force_animations')) if runtime else '?'}",
        f"GALLIUM_DRIVER     : {runtime.get('gallium_driver') or '-'}",
        f"LP_NUM_THREADS     : {runtime.get('llvmpipe_threads') or '-'}",
        f"Extension AnimTune : {extension_state}",
        f"AnimationsEnabled  : {_yn(report.get('animations_enabled'))}",
        f"GSettings          : {settings_values or 'schema belum terpasang'}",
        f"Drop-in AnimTune   : {dropin or 'belum ada'}",
        f"Drop-in lain       : {', '.join(other_dropins) or '-'}",
        f"Lokasi drop-in     : {report.get('system_dropin_path')}",
    ]

    warnings: list[str] = []
    if hardware is False:
        warnings.append(
            "- Renderer software terdeteksi. Aktifkan 'Paksa animasi' dan gunakan "
            "slowdown factor untuk animasi yang lebih halus."
        )
    if extension_state != "ENABLED":
        warnings.append(
            "- Extension AnimTune belum aktif. Jalankan `animtune install-extension` "
            "lalu logout/login sekali."
        )
    if settings_values is None:
        warnings.append(
            "- Schema GSettings belum terpasang; setting live belum bisa dipakai."
        )
    if report.get("force_flag_supported") is False:
        warnings.append(
            "- GNOME Shell ini tidak mendukung --force-animations; extension akan "
            "memakai fallback uninhibit_animations()."
        )

    if dropin and runtime:
        configured = dropin.get("factor")
        active = runtime.get("slowdown_factor")
        pending_factor = (
            configured is not None
            and active is not None
            and abs(float(configured) - float(active)) > 0.001
        )
        pending_force = bool(dropin.get("force_animations")) and not bool(
            runtime.get("force_animations")
        )
        if pending_factor or pending_force:
            warnings.append(
                "- Drop-in AnimTune belum aktif di Shell yang berjalan; "
                "logout/login diperlukan."
            )

    if warnings:
        lines.extend(["", "Peringatan:", *warnings])

    return "\n".join(lines)
