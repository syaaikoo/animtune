# Changelog

All notable changes to AnimTune are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.1] - 2026-12-05

### Added

- New app icon: modern control-dial design (play triangle, speed dial ring,
  motion lines).
- Professional README: feature table, quick start, CLI reference, architecture
  diagram, security model, troubleshooting, dark/light GUI screenshots.

### Changed

- GUI: compact preset chips (0.5× … 20×), flat button styling, `INSTALLED`
  banner state for freshly installed extensions.
- Detection: reports `INSTALLED` (not `NOT_INSTALLED`) when extension files
  exist but `gnome-extensions` cannot list them yet (post-install on Wayland).

## [0.1.0] - 2026-12-05

### Added

- GTK4/libadwaita GUI for GNOME Shell animation tuning.
- CLI with `status`, `doctor`, `set`, `force`, `apply-system`,
  `remove-system`, `install-extension`, `remove-extension`, and `reset`.
- GNOME Shell extension for live changes to `slow_down_factor` and
  `force_animations`.
- Shared GSettings schema (`io.github.syaaikoo.AnimTune`).
- systemd user drop-in writer for `GNOME_SHELL_SLOWDOWN_FACTOR`,
  `--force-animations`, `GALLIUM_DRIVER=llvmpipe`, and `LP_NUM_THREADS`.
- Privileged helper invoked through `pkexec` or `sudo`, with fixed paths and
  validated arguments.
- Detection of GNOME Shell version, session type, hardware/software rendering,
  extension state, and current animation state.
- `.deb` build script, unit tests, gjs syntax check, and GitHub Actions CI.

### Known limitations

- The live path requires the GNOME Shell extension; on Wayland a newly installed
  extension is loaded only after logging out and back in.
- `--force-animations` is available on GNOME 49/50; GNOME 46–48 use the
  extension fallback.
- The systemd drop-in affects systemd-managed GNOME Shell sessions, normally
  Wayland sessions.
- GDM/login-screen tuning and Flatpak packaging are not included yet.

[0.1.0]: https://github.com/syaaikoo/animtune/releases/tag/v0.1.0
