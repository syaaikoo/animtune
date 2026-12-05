# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | yes |

## Reporting a vulnerability

Please report security issues privately using GitHub's
[private vulnerability reporting](https://github.com/syaaikoo/animtune/security/advisories/new)
instead of opening a public issue. Include:

- the AnimTune version and how it was installed (`.deb`, source, commit);
- GNOME Shell version, session type, and distribution;
- a minimal reproduction;
- the impact you believe is possible.

You should receive a response within a few days. Please give us time to release a
fix before public disclosure.

## Threat model

AnimTune has two execution contexts:

1. **User context** — the GTK app, CLI, GSettings writes, and the GNOME Shell
   extension. These run with the normal user's privileges and must not require
   root.
2. **Root context** — `animtune-helper`, started by `pkexec` (polkit) or
   `sudo`. Its only jobs are:
   - write `/etc/systemd/user/org.gnome.Shell@.service.d/zz-animtune.conf`;
   - copy the **packaged** extension from `/usr/share/animtune/extension` to
     `/usr/share/gnome-shell/extensions/animtune@syaaikoo.github.io`;
   - compile the GSettings schema in `/usr/share/glib-2.0/schemas`;
   - remove the two paths it manages.

Design rules:

- The helper never executes a shell and never accepts arbitrary commands.
- The helper validates the animation factor and thread count.
- The helper writes only fixed paths; it does not follow a user-supplied source
  directory for system extension installs.
- The helper requires `euid == 0`; it cannot be tricked into running privileged
  actions as a normal user.
- AnimTune never stores or transmits passwords. Authentication is handled by
  polkit or `sudo`.

Out of scope for 0.1.0:

- A compromised local user with `sudo`/polkit rights can already modify the
  system; AnimTune does not try to defend against that.
- GDM/login-screen configuration.
- Flatpak/sandbox integration.

## Hardening notes for packagers

- Keep `/usr/libexec/animtune-helper` root-owned and not writable by users.
- Keep `/usr/share/animtune/extension` root-owned.
- Do not add user-controlled arguments to the helper without a security review.
- The systemd drop-in only sets environment variables and an `ExecStart` line;
  review any change to it carefully.
