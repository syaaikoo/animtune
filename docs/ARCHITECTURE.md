# Architecture

AnimTune is deliberately split into a user-facing layer and a very small
privileged layer. The GNOME Shell extension is the live control path; a systemd
user drop-in handles login-time environment variables.

```text
                 GSettings (live, per user)
  +-----------------------------+          +------------------------------+
  | animtune / animtune-gui     |  write   | GNOME Shell extension        |
  |  - detection                +--------->|  - slow_down_factor          |
  |  - validation               |          |  - force_animations          |
  |  - helper client            |          |  - reacts to changed::*      |
  +--------------+--------------+          +------------------------------+
                 |
                 | pkexec / sudo (system actions only)
                 v
  +-----------------------------+
  | animtune-helper (root)      |
  |  - fixed paths              |
  |  - validated arguments      |
  |  - no shell                 |
  +-----------------------------+
        |                    |
        v                    v
  systemd drop-in       packaged extension
  /etc/systemd/user/    /usr/share/animtune/extension
  org.gnome.Shell@.service.d/zz-animtune.conf
```

## Packages

| Module | Responsibility |
|---|---|
| `animtune.constants` | App ID, schema ID, extension UUID, fixed paths, factor limits |
| `animtune.validation` | Shared factor/thread/boolean validation |
| `animtune.systemd` | Render, parse, and atomically write the drop-in |
| `animtune.detect` | GNOME version, session, renderer, extension and animation state |
| `animtune.settings` | Read/write the shared GSettings schema |
| `animtune.extension` | Install/enable/remove the user extension |
| `animtune.helper_client` | Build and run `pkexec`/`sudo` helper commands |
| `animtune.helper` | Root-only actions; the only privileged code |
| `animtune.cli` | `animtune` command line |
| `animtune.gui` | GTK4/libadwaita interface |
| `extension/extension.js` | Live application of settings inside GNOME Shell |
| `extension/prefs.js` | Extension preferences page |

## Data flow

### Live change

1. CLI or GUI validates a factor (0.1–50.0).
2. It writes `slowdown-factor` / `force-animations` to GSettings.
3. The extension's `changed::` handlers run in the Shell process.
4. The extension sets `St.Settings.get().slow_down_factor` and, on GNOME 50+,
   `global.force_animations`.
5. On GNOME 46–48, the fallback calls
   `St.Settings.get().uninhibit_animations()` when force is enabled.

The extension does not own a D-Bus service: GSettings is the IPC layer, which
also means the CLI, GUI, and extension cannot drift apart.

### Persistent change

1. The helper validates factor/threads and renders a deterministic drop-in.
2. The CLI/GUI invokes the helper through `pkexec` (or `sudo --sudo`).
3. The helper writes the file atomically (temp file + `os.replace`).
4. The user session runs `systemctl --user daemon-reload`.
5. After logout/login, the user manager starts GNOME Shell with:
   - `GNOME_SHELL_SLOWDOWN_FACTOR=<factor>`;
   - `--force-animations` when enabled;
   - `GALLIUM_DRIVER=llvmpipe` and `LP_NUM_THREADS` when software rendering is
     selected.

`gnome-shell` reads `GNOME_SHELL_SLOWDOWN_FACTOR` in `environment.js` and sets
`St.Settings.slow_down_factor`. The `--force-animations` flag sets
`global.force_animations` at startup.

## Why the drop-in is not live

Environment variables and `ExecStart` are properties of a running process. There
is no supported way to inject them into GNOME Shell without restarting it. The
extension is therefore the primary user experience; the drop-in exists for
settings that must be in place before the extension loads (and for recovery).

## Security boundary

The helper is the only root code. It has no `--source` argument for extension
installs: the packaged copy is the only source. It does not use a shell. Paths
are constants and arguments are parsed with `argparse` and validated with the
same functions used by the CLI.

The helper is invoked with the absolute path
`/usr/libexec/animtune-helper` when installed from the `.deb`, and with the
checkout's `helper/animtune-helper` during development.

## Compatibility strategy

| Feature | GNOME 46–48 | GNOME 49–50 |
|---|---|---|
| `slow_down_factor` | yes | yes |
| `global.force_animations` | no | yes |
| `--force-animations` flag | not guaranteed | yes |
| extension fallback | `uninhibit_animations()` | not needed |

`animtune status` reports whether `gnome-shell --help` advertises
`--force-animations`; the GUI/CLI does not assume it exists.
