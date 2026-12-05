"""Client for the privileged AnimTune helper."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .constants import SYSTEM_HELPER
from .systemd import DropinConfig


class HelperError(RuntimeError):
    """Raised when the privileged helper cannot be invoked."""


def _repo_helper() -> Path:
    return Path(__file__).resolve().parents[2] / "helper" / "animtune-helper"


def helper_path() -> Path:
    if SYSTEM_HELPER.exists():
        return SYSTEM_HELPER
    installed = shutil.which("animtune-helper")
    if installed:
        return Path(installed)
    return _repo_helper()


def _command(args: list[str], use_sudo: bool = False) -> list[str]:
    helper = str(helper_path())
    if not Path(helper).exists():
        raise HelperError(
            "Helper tidak ditemukan. Pastikan paket animtune terpasang, "
            "atau jalankan dari checkout repo."
        )

    if os.geteuid() == 0:
        return [helper, *args]

    if use_sudo:
        if shutil.which("sudo"):
            return ["sudo", helper, *args]
        raise HelperError("sudo tidak ditemukan.")

    if shutil.which("pkexec"):
        return ["pkexec", helper, *args]
    if shutil.which("sudo"):
        return ["sudo", helper, *args]

    raise HelperError("Butuh pkexec atau sudo untuk aksi sistem.")


def run(
    args: list[str], use_sudo: bool = False, timeout: int = 180
) -> subprocess.CompletedProcess[str]:
    command = _command(args, use_sudo=use_sudo)
    try:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise HelperError("Aksi sistem timeout.") from exc


def apply_system(
    config: DropinConfig, use_sudo: bool = False
) -> subprocess.CompletedProcess[str]:
    args = [
        "apply",
        "--factor",
        f"{config.factor:g}",
        "--force",
        str(bool(config.force_animations)).lower(),
        "--llvmpipe",
        str(bool(config.llvmpipe)).lower(),
        "--threads",
        str(config.threads),
    ]
    return run(args, use_sudo=use_sudo)


def remove_system(use_sudo: bool = False) -> subprocess.CompletedProcess[str]:
    return run(["remove"], use_sudo=use_sudo)


def install_extension_system(
    use_sudo: bool = False,
) -> subprocess.CompletedProcess[str]:
    return run(["install-extension"], use_sudo=use_sudo)


def remove_extension_system(
    use_sudo: bool = False,
) -> subprocess.CompletedProcess[str]:
    return run(["remove-extension"], use_sudo=use_sudo)
