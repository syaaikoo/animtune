#!/usr/bin/env python3
"""Syntax-check the GNOME Shell extension with gjs.

We cannot import ``resource:///org/gnome/shell/...`` outside a running
GNOME Shell, but gjs can still parse an ES module.  The imports are stripped
and the two base classes are replaced with empty stubs; everything inside the
class bodies is only executed at runtime, so a successful parse catches the
mistakes that matter for CI (unbalanced braces, bad syntax, etc.).
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STUBS = """\
const Extension = class {};
const ExtensionPreferences = class {};
const St = {Settings: {get: () => ({})}};
const Adw = new Proxy({}, {get: () => class {}});
const Gio = {SettingsBindFlags: {DEFAULT: 0}};
const Gtk = {};
"""

IMPORT_RE = re.compile(r"^\s*import\s+.*?;\s*$", re.MULTILINE)
EXPORT_RE = re.compile(r"^export\s+default\s+class", re.MULTILINE)


def check(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    text = IMPORT_RE.sub("", text)
    text = EXPORT_RE.sub("class", text)
    source = STUBS + "\n" + text

    with tempfile.TemporaryDirectory(prefix="animtune-js-") as tmp:
        candidate = Path(tmp) / "check.js"
        candidate.write_text(source, encoding="utf-8")
        proc = subprocess.run(
            ["gjs", "-m", str(candidate)],
            capture_output=True,
            text=True,
            check=False,
        )

    if proc.returncode != 0:
        print(f"FAIL {path.relative_to(ROOT)}", file=sys.stderr)
        print(proc.stderr or proc.stdout, file=sys.stderr)
        return False

    print(f"OK   {path.relative_to(ROOT)}")
    return True


def main() -> int:
    if shutil.which("gjs") is None:
        print("gjs is required for the JavaScript syntax check", file=sys.stderr)
        return 2

    files = [ROOT / "extension" / "extension.js", ROOT / "extension" / "prefs.js"]
    return 0 if all(check(path) for path in files) else 1


if __name__ == "__main__":
    raise SystemExit(main())
