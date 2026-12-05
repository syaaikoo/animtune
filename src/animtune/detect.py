"""Detection helpers for GNOME Shell, session and renderer."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from .constants import (
    EXTENSION_UUID,
    SYSTEM_EXTENSION_DIR,
    SYSTEMD_FILE,
    USER_EXTENSION_DIR,
)
from .systemd import list_dropins, read_dropin


def _run(cmd: list[str], timeout: int = 8) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def parse_shell_version(text: str) -> str | None:
    """Extract a version from `gnome-shell --version` output."""
    match = re.search(r"GNOME Shell\s+(\d+(?:\.\d+)*)", text)
    if match:
        return match.group(1)
    match = re.search(r"(\d+\.\d+(?:\.\d+)*)", text)
    return match.group(1) if match else None


def gnome_shell_version() -> str | None:
    proc = _run(["gnome-shell", "--version"])
    if proc is None:
        return None
    return parse_shell_version(proc.stdout + proc.stderr)


def major_version(version: str | None) -> int | None:
    if not version:
        return None
    try:
        return int(version.split(".", 1)[0])
    except ValueError:
        return None


def has_force_flag(help_text: str) -> bool:
    return "--force-animations" in help_text


def force_flag_supported() -> bool:
    proc = _run(["gnome-shell", "--help"])
    if proc is None:
        return False
    return has_force_flag(proc.stdout + proc.stderr)


def session_type() -> str:
    return os.environ.get("XDG_SESSION_TYPE", "unknown")


def shell_pid() -> int | None:
    """Return the current user's GNOME Shell PID, if it can be found."""
    proc = _run(["pgrep", "-u", str(os.getuid()), "-x", "gnome-shell"])
    if proc is None or proc.returncode != 0:
        return None
    for line in proc.stdout.splitlines():
        try:
            return int(line.strip())
        except ValueError:
            continue
    return None


def shell_runtime() -> dict[str, object] | None:
    """Read the effective environment and flags of the running GNOME Shell.

    This exposes values injected by *any* systemd drop-in, including files not
    managed by AnimTune, which is useful when diagnosing an old override.
    """
    pid = shell_pid()
    if pid is None:
        return None

    env: dict[str, str] = {}
    try:
        raw = Path(f"/proc/{pid}/environ").read_bytes()
    except OSError:
        raw = b""
    for item in raw.split(b"\0"):
        if b"=" not in item:
            continue
        key, value = item.split(b"=", 1)
        env[key.decode("utf-8", "replace")] = value.decode("utf-8", "replace")

    cmdline: list[str] = []
    try:
        raw_cmdline = Path(f"/proc/{pid}/cmdline").read_bytes()
        cmdline = [
            part.decode("utf-8", "replace")
            for part in raw_cmdline.split(b"\0")
            if part
        ]
    except OSError:
        pass

    factor = env.get("GNOME_SHELL_SLOWDOWN_FACTOR")
    try:
        factor_value: float | None = float(factor) if factor is not None else None
    except ValueError:
        factor_value = None

    return {
        "pid": pid,
        "slowdown_factor": factor_value,
        "slowdown_factor_env": factor,
        "force_animations": "--force-animations" in cmdline,
        "gallium_driver": env.get("GALLIUM_DRIVER"),
        "llvmpipe_threads": env.get("LP_NUM_THREADS"),
    }


@dataclass(frozen=True)
class RendererInfo:
    hardware_accelerated: bool
    renderer: str
    render_nodes: list[str]
    cpu_threads: int
    recommended_threads: int

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def detect_renderer() -> RendererInfo:
    """Detect hardware vs software rendering without assuming a GPU exists."""
    nodes: list[str] = []
    dri = Path("/dev/dri")
    if dri.is_dir():
        nodes = sorted(str(path) for path in dri.glob("renderD*"))

    renderer = "unknown"
    hardware_accelerated = bool(nodes)

    glxinfo = shutil.which("glxinfo")
    if glxinfo:
        proc = _run([glxinfo, "-B"])
        if proc and proc.returncode == 0:
            for line in proc.stdout.splitlines():
                if "OpenGL renderer string:" in line:
                    renderer = line.split(":", 1)[1].strip()
                    break
            lowered = renderer.lower()
            if any(token in lowered for token in ("llvmpipe", "softpipe", "swrast", "software")):
                hardware_accelerated = False

    # Mutter logs this when it has to fall back to software rendering, and
    # Mesa logs the active renderer when it initialises.  Searching the whole
    # boot (rather than the last N lines) keeps detection reliable on long
    # running sessions; --grep is supported by systemd/journalctl >= 237.
    journal = _run(
        [
            "journalctl",
            "--user",
            "-b",
            "--no-pager",
            "-o",
            "cat",
            "--grep=llvmpipe|softpipe|swrast|Failed to initialize accelerated",
        ],
        timeout=8,
    )
    if journal and journal.returncode == 0:
        output = journal.stdout
        if "Failed to initialize accelerated" in output:
            hardware_accelerated = False
        for line in output.splitlines():
            lowered = line.lower()
            for token in ("llvmpipe", "softpipe", "swrast"):
                if token in lowered:
                    renderer = token
                    hardware_accelerated = False
                    break
            if renderer != "unknown":
                break

    cpu_threads = os.cpu_count() or 1
    return RendererInfo(
        hardware_accelerated=hardware_accelerated,
        renderer=renderer,
        render_nodes=nodes,
        cpu_threads=cpu_threads,
        recommended_threads=min(cpu_threads, 16),
    )


def extension_installed() -> bool:
    """Return True when the extension files exist for this user or system-wide."""
    return any(
        (directory / "metadata.json").is_file()
        for directory in (USER_EXTENSION_DIR, SYSTEM_EXTENSION_DIR)
    )


def extension_state(uuid: str = EXTENSION_UUID) -> str:
    """Return ENABLED, DISABLED, ERROR, INSTALLED or NOT_INSTALLED.

    ``gnome-extensions info`` only knows about extensions loaded by the
    running Shell.  After installing on Wayland the files exist but the Shell
    cannot load them until the next login, so fall back to the filesystem and
    report INSTALLED instead of NOT_INSTALLED.
    """
    proc = _run(["gnome-extensions", "info", uuid])
    if proc is None or proc.returncode != 0:
        return "INSTALLED" if extension_installed() else "NOT_INSTALLED"

    output = proc.stdout + proc.stderr
    if "State: ENABLED" in output:
        return "ENABLED"
    if "State: DISABLED" in output:
        return "DISABLED"
    if "State: ERROR" in output:
        return "ERROR"
    return "INSTALLED"


def animations_enabled() -> bool | None:
    proc = _run(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            "org.gnome.Shell.Introspect",
            "--object-path",
            "/org/gnome/Shell/Introspect",
            "--method",
            "org.freedesktop.DBus.Properties.Get",
            "org.gnome.Shell.Introspect",
            "AnimationsEnabled",
        ]
    )
    if proc is None or proc.returncode != 0:
        return None
    return "true" in proc.stdout.lower()


def collect_status() -> dict[str, object]:
    """Collect a diagnostics dictionary used by status/doctor and the GUI."""
    from . import settings  # local import keeps detect usable without PyGObject

    version = gnome_shell_version()
    renderer = detect_renderer()
    values = settings.read_values_optional()
    dropin = read_dropin(SYSTEMD_FILE)
    runtime = shell_runtime()

    return {
        "version": version,
        "major_version": major_version(version),
        "session_type": session_type(),
        "force_flag_supported": force_flag_supported(),
        "renderer": renderer.as_dict(),
        "extension_state": extension_state(),
        "animations_enabled": animations_enabled(),
        "settings": values,
        "system_dropin": dropin,
        "system_dropin_path": str(SYSTEMD_FILE),
        "system_dropin_files": [path.name for path in list_dropins()],
        "shell_runtime": runtime,
    }
