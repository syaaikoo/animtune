#!/usr/bin/env bash
# Build a self-contained .deb without debhelper or network access.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERSION="$(PYTHONPATH="$ROOT/src" python3 -c 'from animtune.constants import VERSION; print(VERSION)')"
ARCH="$(dpkg --print-architecture)"
PKG="animtune"
STAGE="$ROOT/build/deb/${PKG}_${VERSION}_${ARCH}"
OUT="$ROOT/dist/${PKG}_${VERSION}_${ARCH}.deb"

rm -rf "$STAGE" "$OUT"
mkdir -p "$STAGE/DEBIAN"
mkdir -p "$STAGE/usr/lib/python3/dist-packages/animtune"
mkdir -p "$STAGE/usr/bin"
mkdir -p "$STAGE/usr/libexec"
mkdir -p "$STAGE/usr/share/animtune"
mkdir -p "$STAGE/usr/share/applications"
mkdir -p "$STAGE/usr/share/glib-2.0/schemas"
mkdir -p "$STAGE/usr/share/icons/hicolor/scalable/apps"
mkdir -p "$STAGE/usr/share/metainfo"
mkdir -p "$STAGE/usr/share/doc/animtune"

install -m 644 src/animtune/*.py "$STAGE/usr/lib/python3/dist-packages/animtune/"
install -m 755 helper/animtune-helper "$STAGE/usr/libexec/animtune-helper"

install -m 644 data/io.github.syaaikoo.AnimTune.desktop "$STAGE/usr/share/applications/"
install -m 644 data/io.github.syaaikoo.AnimTune.metainfo.xml "$STAGE/usr/share/metainfo/"
install -m 644 data/icons/io.github.syaaikoo.AnimTune.svg \
    "$STAGE/usr/share/icons/hicolor/scalable/apps/"
install -m 644 extension/schemas/io.github.syaaikoo.AnimTune.gschema.xml \
    "$STAGE/usr/share/glib-2.0/schemas/"

# Packaged extension source, used by `animtune install-extension --system`.
cp -a extension "$STAGE/usr/share/animtune/extension"
rm -f "$STAGE/usr/share/animtune/extension/schemas/gschemas.compiled"

cat > "$STAGE/usr/bin/animtune" <<'EOF'
#!/bin/sh
exec python3 -m animtune "$@"
EOF

cat > "$STAGE/usr/bin/animtune-gui" <<'EOF'
#!/bin/sh
exec python3 -m animtune.gui "$@"
EOF

chmod 755 "$STAGE/usr/bin/animtune" "$STAGE/usr/bin/animtune-gui"

cat > "$STAGE/usr/share/doc/animtune/copyright" <<EOF
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: animtune
Source: https://github.com/syaaikoo/animtune

Files: *
Copyright: 2026 Airaa Cheisyaa
License: GPL-3.0-or-later
 On Debian systems the complete text of the GNU General Public License
 version 3 can be found in /usr/share/common-licenses/GPL-3.
EOF

install -m 644 CHANGELOG.md "$STAGE/usr/share/doc/animtune/changelog.md"
install -m 644 LICENSE "$STAGE/usr/share/doc/animtune/LICENSE"

INSTALLED_SIZE="$(du -sk "$STAGE/usr" | cut -f1)"

cat > "$STAGE/DEBIAN/control" <<EOF
Package: $PKG
Version: $VERSION
Section: gnome
Priority: optional
Architecture: $ARCH
Installed-Size: $INSTALLED_SIZE
Maintainer: Airaa Cheisyaa <182277486+syaaikoo@users.noreply.github.com>
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1, libglib2.0-bin, gnome-shell (>= 46), systemd, pkexec | policykit-1
Recommends: sudo
Homepage: https://github.com/syaaikoo/animtune
Description: tune GNOME Shell animation speed, including software rendering
 AnimTune changes GNOME Shell's animation slow-down factor, force-enables
 animations when Mutter falls back to software rendering (llvmpipe), and can
 persist the settings through a systemd user drop-in. It includes a GTK4 GUI,
 a CLI, and a GNOME Shell extension for live changes.
EOF

cat > "$STAGE/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e

if command -v glib-compile-schemas >/dev/null 2>&1; then
    glib-compile-schemas /usr/share/glib-2.0/schemas >/dev/null 2>&1 || true
fi

exit 0
EOF

cat > "$STAGE/DEBIAN/postrm" <<'EOF'
#!/bin/sh
set -e

if [ "$1" = remove ] || [ "$1" = purge ]; then
    rm -rf /usr/share/gnome-shell/extensions/animtune@syaaikoo.github.io
fi

if command -v glib-compile-schemas >/dev/null 2>&1; then
    glib-compile-schemas /usr/share/glib-2.0/schemas >/dev/null 2>&1 || true
fi

exit 0
EOF

chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/postrm"

# md5sums, relative to the package root, as dpkg expects.
(
    cd "$STAGE"
    find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums
)

mkdir -p "$ROOT/dist"
dpkg-deb --root-owner-group --build "$STAGE" "$OUT"

echo
echo "Built $OUT"
dpkg-deb --info "$OUT" | sed -n '1,20p'
