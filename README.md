# AnimTune

[![CI](https://github.com/syaaikoo/animtune/actions/workflows/ci.yml/badge.svg)](https://github.com/syaaikoo/animtune/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/syaaikoo/animtune?color=blue)](https://github.com/syaaikoo/animtune/releases/latest)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg)](LICENSE)

**Tune GNOME Shell animation speed — especially on machines without a 3D GPU.**

AnimTune is a small Linux application for controlling GNOME Shell's animation
slow-down factor. It is built for the awkward cases: virtual machines, remote
desktops, and systems where GNOME falls back to software rendering (`llvmpipe`).
It keeps animations smooth and controllable even when Mutter disables them by
default.

<div align="center">
  <table>
    <tr>
      <td><b>Dark mode</b></td>
      <td><b>Light mode</b></td>
    </tr>
    <tr>
      <td><img src="docs/assets/animtune-dark.png" width="380" alt="AnimTune dark mode"/></td>
      <td><img src="docs/assets/animtune-light.png" width="380" alt="AnimTune light mode"/></td>
    </tr>
  </table>
</div>

AnimTune provides:

- **GTK4 / libadwaita GUI** — graphical control of animation speed and options.
- **CLI** — `status`, `set`, `force`, `apply-system`, `install-extension`, and more.
- **GNOME Shell extension** — applies `slow_down_factor` and `force_animations` live.
- **systemd user drop-in** — settings that survive reboot (`GNOME_SHELL_SLOWDOWN_FACTOR`, `--force-animations`, llvmpipe tuning).
- **llvmpipe tuning** — `GALLIUM_DRIVER=llvmpipe` and `LP_NUM_THREADS` for software rendering.
- **Narrow privileged helper** — `pkexec` (polkit) by default, `sudo` fallback; fixed paths and validated arguments only.

Targets **GNOME Shell 46–50** and **Ubuntu 24.04–26.04**. Works without a physical GPU.

---

## Animation factor

`1.0` is normal speed. Values above `1.0` make animations slower; values below
`1.0` make them faster. On software-rendered sessions (llvmpipe), a factor of
`7–10` usually produces smooth slow-motion that helps the shell feel deliberate
rather than abrupt.

| Knob | Live | Persistent | Root needed |
|---|---|---|---|
| `St.Settings.slow_down_factor` | yes, via extension | GSettings | no |
| `global.force_animations` | yes, via extension (GNOME 50+) | GSettings | no |
| `GNOME_SHELL_SLOWDOWN_FACTOR` | no, login only | systemd drop-in | yes |
| `gnome-shell --force-animations` | no, login only | systemd drop-in | yes |
| `GALLIUM_DRIVER=llvmpipe` / `LP_NUM_THREADS` | no, login only | systemd drop-in | yes |

The extension handles **live** changes; the systemd drop-in handles
**login-time** changes. Both share one GSettings schema, so there is no custom
D-Bus service to keep in sync.

---

## Installation

### From `.deb` (recommended on Ubuntu)

Download the latest `.deb` from the [releases page](https://github.com/syaaikoo/animtune/releases), then:

```bash
sudo apt install ./animtune_0.1.0_amd64.deb
animtune install-extension   # install the Shell extension for your user
# Log out and back in once so GNOME Shell loads the extension
animtune status
animtune set 7 --force       # slow animations 7x, force them on
```

Or install the extension for every user:

```bash
animtune install-extension --system   # pkexec prompt
# log out and back in
```

### From source

Requirements on Ubuntu:

```bash
sudo apt install \
  make python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 \
  libglib2.0-bin gnome-shell pkexec
```

Build and install:

```bash
git clone https://github.com/syaaikoo/animtune.git
cd animtune
make test
make deb
sudo apt install ./dist/animtune_0.1.0_amd64.deb
```

If `make` is unavailable, run `./packaging/build-deb.sh` directly after
`PYTHONPATH=src python3 -m unittest discover -s tests`.

For development without installing system-wide:

```bash
PYTHONPATH=src python3 -m animtune status
PYTHONPATH=src python3 -m animtune install-extension
# log out and back in
PYTHONPATH=src python3 -m animtune set 7 --force
```

The extension source is discovered from `extension/` when running from a
checkout and from `/usr/share/animtune/extension` when installed by the `.deb`.

---

## Usage

### GUI

```bash
animtune-gui
```

The window shows the detected GNOME version, session type, renderer
(hardware vs llvmpipe software), extension state, and whether animations are
currently enabled. Controls:

- **Slowdown factor** — 0.1× to 50× with presets (0.5×, 1×, 2×, 3×, 5×, 7×, 10×, 20×).
- **Force animations** — keep animations alive under software rendering, VNC, or remote desktop.
- **llvmpipe threads** — optional `LP_NUM_THREADS` for system-wide setup.
- **Apply now** — write GSettings and let the extension react live.
- **Write system config** — run the privileged helper through `pkexec`/`sudo`.
- **Install extension** — copy the extension to the user directory.
- **Reset** — factor 1.0, force off, threads 0.
- **Copy report** — copy a diagnostics report for bug reports.

### CLI

```bash
animtune status                    # human-readable diagnostics
animtune status --json             # machine-readable diagnostics
animtune doctor                    # detailed report + warnings

animtune set 7                     # live: slow animations 7x
animtune set 7 --force             # also force animations on
animtune set 7 --force --system    # live + persistent systemd drop-in
animtune set 0.7                   # speed animations up

animtune force on
animtune force off

animtune apply-system --factor 7 --force --llvmpipe --threads 4
animtune remove-system

animtune install-extension         # user install (no root)
animtune install-extension --system
animtune remove-extension [--system]

animtune reset [--system]
```

`--sudo` can be added to system actions to use `sudo` instead of `pkexec`:

```bash
animtune set 7 --force --system --sudo
```

The systemd drop-in is written to:

```text
/etc/systemd/user/org.gnome.Shell@.service.d/zz-animtune.conf
```

Example contents:

```ini
# Generated by AnimTune. Do not edit this file by hand.
# Re-run `animtune apply-system` to regenerate it.
[Service]
ExecStart=
ExecStart=/usr/bin/gnome-shell --mode=%i --force-animations
Environment=GNOME_SHELL_SLOWDOWN_FACTOR=7
Environment=GALLIUM_DRIVER=llvmpipe
Environment=LP_NUM_THREADS=4
```

Log out and back in after changing the drop-in; environment variables cannot be
injected into an already-running GNOME Shell. Use the extension for live changes.

---

## How it works

```text
animtune-gui / animtune (GTK4 + CLI)
                │ GSettings (live)        │ pkexec / sudo
                ▼                         ▼
┌──────────────────────────────┐  ┌──────────────────────────────┐
│ GNOME Shell extension        │  │ animtune-helper (root)       │
│  - slow_down_factor          │  │  - write systemd drop-in     │
│  - force_animations          │  │  - install packaged extension│
│  - react to GSettings changes│  │  - fixed paths, validated args│
└──────────────────────────────┘  └──────────────────────────────┘
                │
                ▼
        St.Settings / ShellGlobal
```

1. The GUI and CLI write the shared GSettings schema
   `io.github.syaaikoo.AnimTune`.
2. The extension listens for `changed::slowdown-factor` and
   `changed::force-animations` and applies them to `St.Settings` and
   `global.force_animations`.
3. On GNOME versions without `global.force_animations`, the extension falls back
   to `St.Settings.uninhibit_animations()`.
4. For login-time behavior, the privileged helper writes a systemd user drop-in
   with `GNOME_SHELL_SLOWDOWN_FACTOR`, `--force-animations`, and optional
   llvmpipe variables.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for details.

---

## Security model

- The GUI and CLI run as the normal user.
- System actions go through the small `animtune-helper`, executed with
  `pkexec` (polkit) by default, or `sudo` when `--sudo` is passed.
- The helper never runs a shell and only accepts a fixed set of actions.
- The helper writes only to fixed paths:
  - `/etc/systemd/user/org.gnome.Shell@.service.d/zz-animtune.conf`
  - `/usr/share/gnome-shell/extensions/animtune@syaaikoo.github.io/`
  - `/usr/share/glib-2.0/schemas/`
- The system-wide extension install uses the **packaged** copy under
  `/usr/share/animtune/extension`; callers cannot point the root helper at an
  arbitrary directory.
- No password is stored by AnimTune.

See [SECURITY.md](SECURITY.md) for the full threat model and reporting process.

---

## Requirements

- Linux with GNOME Shell 46–50 (Wayland or X11);
- Python 3.10+ with PyGObject;
- GTK 4 and libadwaita for the GUI;
- `pkexec` (polkit) or `sudo` for system-wide changes;
- `systemd` user manager for persistent environment variables;
- `glib-compile-schemas` (package `libglib2.0-bin` on Ubuntu).

The CLI and extension work without a physical GPU. The GUI needs GTK4, not a
GPU; it runs fine on llvmpipe.

---

## Testing

```bash
make test            # unit tests (stdlib unittest, pytest-compatible)
make schema          # strict GSettings schema validation
make jscheck         # syntax-check extension.js and prefs.js with gjs
make extension-pack  # build the extension zip in dist/
make deb             # build dist/animtune_<version>_<arch>.deb
```

CI runs the same checks on Ubuntu, plus a `.deb` build artifact. See
[.github/workflows/ci.yml](.github/workflows/ci.yml).

Detection and CLI were exercised on:

- Ubuntu 26.04, GNOME Shell 50.1, Wayland, QXL + llvmpipe.

---

## Troubleshooting

### Animations are still disabled

1. Check `animtune status`. `AnimationsEnabled` should be `true`.
2. Make sure the extension state is `ENABLED` (or `INSTALLED` after a fresh
   install — log out and back in on Wayland).
3. On GNOME 46–48, `--force-animations` may be unavailable; the extension
   fallback should still force animations on.

### `pkexec` fails or no authentication agent is available

Use the sudo fallback:

```bash
animtune set 7 --force --system --sudo
```

### The drop-in has no effect until logout

Environment variables are read by GNOME Shell at startup. There is no safe way
to change them in a running process; the extension is the live path.

### How do I undo everything?

```bash
animtune reset --system
animtune remove-extension
sudo apt remove animtune
```

---

## Limitations / roadmap

- The extension is the live path; the systemd drop-in only affects
  systemd-managed GNOME Shell sessions (typically Wayland).
- GDM/login-screen tuning is not included in 0.1.0.
- Flatpak packaging is not supported because the app needs to install a Shell
  extension and a systemd drop-in.
- Planned: translations, X11-specific testing, a system-wide mode for all
  users, and a small animation preview.

---

## Contributing

Bug reports and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md)
first. Please do not include secrets, passwords, or full `journalctl` dumps with
personal data in issues.

## License

AnimTune is licensed under the **GNU General Public License v3.0 or later**.
See [LICENSE](LICENSE).
