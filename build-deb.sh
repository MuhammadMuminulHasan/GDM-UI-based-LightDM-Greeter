#!/bin/sh
# Builds GDM-UI-based-LightDM-Greeter.deb from this folder (needs dpkg-deb).
# Package version and maintainer (edit here for a new release):
VERSION="1.1.1"
MAINTAINER="Muhammad Muminul Hasan <mumindk09@gmail.com>"

set -e
cd "$(dirname "$0")"
PKG=gdm-ui-based-lightdm-greeter
OUT=GDM-UI-based-LightDM-Greeter.deb
ROOT=$(mktemp -d)
trap 'rm -rf "$ROOT"' EXIT
chmod 755 "$ROOT"

sh ./install.sh "$ROOT"

mkdir -p "$ROOT/DEBIAN"
SIZE=$(du -sk --exclude=DEBIAN "$ROOT" | cut -f1)
sed -e "s|@VERSION@|$VERSION|" -e "s|@MAINTAINER@|$MAINTAINER|" \
    debian/control.in > "$ROOT/DEBIAN/control"
echo "Installed-Size: $SIZE" >> "$ROOT/DEBIAN/control"
install -m755 debian/preinst debian/postinst debian/prerm debian/postrm "$ROOT/DEBIAN/"
find "$ROOT" -type d -exec chmod 755 {} +
( cd "$ROOT" && find . -path ./DEBIAN -prune -o -type f -printf '%P\n' \
    | sort | tr '\n' '\0' | xargs -0 md5sum > DEBIAN/md5sums )

dpkg-deb --root-owner-group --build "$ROOT" "$OUT"
echo "Built $OUT"
