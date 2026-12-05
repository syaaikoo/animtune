# Contributing to AnimTune

Thanks for your interest. AnimTune touches GNOME Shell internals and runs a
small privileged helper, so please keep changes focused and test them on a real
GNOME session when possible.

## Development setup

```bash
sudo apt install \
  python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 \
  libglib2.0-bin gnome-shell gjs pkexec

git clone https://github.com/syaaikoo/animtune.git
cd animtune

PYTHONPATH=src python3 -m animtune status
PYTHONPATH=src python3 -m animtune.gui
```

Useful commands:

```bash
make test       # unit tests
make schema     # strict GSettings schema check
make jscheck    # parse extension.js / prefs.js with gjs
make deb        # build a .deb in dist/
```

## Code style

- Python: 4-space indentation, type hints where practical, `ruff` + `black`
  with a 100-column limit.
- JavaScript: GJS/ES modules, 4-space indentation, semicolons.
- Shell: POSIX `sh` for package scripts, `bash` only when needed.
- Keep user-facing messages consistent with the existing Indonesian UI. English
  documentation is fine.

## Testing changes

1. Run `make test schema jscheck`.
2. Install the extension for your user:
   `PYTHONPATH=src python3 -m animtune install-extension`.
3. Log out and back in on Wayland.
4. Verify live changes with `PYTHONPATH=src python3 -m animtune set 7 --force`
   and check that animations slow down.
5. Test the system path with a throwaway factor and remove it afterwards:
   `PYTHONPATH=src python3 -m animtune apply-system --factor 2 --no-force`
   then `PYTHONPATH=src python3 -m animtune remove-system`.
6. For GUI changes, run `animtune-gui` on both a hardware and a software
   renderer if available.

Please mention the GNOME Shell version, session type (Wayland/X11), and renderer
in pull requests that touch detection or the extension.

## Commits

Use [Conventional Commits](https://www.conventionalcommits.org/):

```text
feat(extension): apply slow_down_factor live
fix(helper): reject out-of-range llvmpipe threads
docs: explain Wayland logout requirement
```

Keep the subject under ~72 characters. Reference issues from the body.

## Pull requests

- Keep diffs small and explain the GNOME versions you tested.
- Do not include passwords, tokens, or personal journal logs.
- Update `CHANGELOG.md` for user-visible changes.
- Security-sensitive changes (helper, pkexec, schema, systemd paths) need a
  short threat-model note in the PR.

## Reporting bugs

Use the bug report template and include `animtune doctor --json` output. Redact
usernames, hostnames, and anything else you consider private.
