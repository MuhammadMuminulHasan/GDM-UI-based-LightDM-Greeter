#!/bin/sh
# Builds GDM-UI-based-LightDM-Greeter.deb from this folder (needs dpkg-deb).
# Package version and maintainer (edit here for a new release):
VERSION="1.0"
MAINTAINER="Muhammad Muminul Hasan <mumindk09@gmail.com>"

set -e
cd "$(dirname "$0")"
PKG=gdm-ui-based-lightdm-greeter
OUT=GDM-UI-based-LightDM-Greeter.deb
ROOT=$(mktemp -d)
trap 'rm -rf "$ROOT"' EXIT
chmod 755 "$ROOT"

install -Dm755 src/gdm-ui-greeter            "$ROOT/usr/bin/gdm-ui-greeter"
install -Dm755 src/gdm-ui-greeter-settings   "$ROOT/usr/bin/gdm-ui-greeter-settings"
install -Dm755 src/gdm-ui-greeter-activate   "$ROOT/usr/bin/gdm-ui-greeter-activate"
install -Dm755 src/gdm-ui-greeter-restore    "$ROOT/usr/bin/gdm-ui-greeter-restore"
install -Dm755 src/gdm-ui-greeter-test       "$ROOT/usr/bin/gdm-ui-greeter-test"
install -Dm755 src/gdm-ui-greeter-apply      "$ROOT/usr/lib/gdm-ui-greeter/gdm-ui-greeter-apply"
install -Dm755 src/gdm-ui-greeter-hw         "$ROOT/usr/lib/gdm-ui-greeter/gdm-ui-greeter-hw"
install -Dm755 src/gdm-ui-greeter-session-cursor \
               "$ROOT/usr/lib/gdm-ui-greeter/gdm-ui-greeter-session-cursor"
install -Dm755 src/gdm-ui-greeter-session-cursor.py \
               "$ROOT/usr/lib/gdm-ui-greeter/gdm-ui-greeter-session-cursor.py"
install -Dm644 src/gdm-ui-greeter-cursor.desktop \
               "$ROOT/etc/xdg/autostart/gdm-ui-greeter-cursor.desktop"
install -Dm644 src/gdmuicommon.py             "$ROOT/usr/lib/gdm-ui-greeter/gdmuicommon.py"
install -Dm755 src/gdm-ui-greeter-userstore   "$ROOT/usr/lib/gdm-ui-greeter/gdm-ui-greeter-userstore"
install -Dm755 src/gdm-ui-greeter-uninstall  "$ROOT/usr/bin/gdm-ui-greeter-uninstall"
install -Dm755 src/gdm-ui-greeter-setup      "$ROOT/usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup"
install -Dm755 src/gdm-ui-greeter-deps       "$ROOT/usr/lib/gdm-ui-greeter/gdm-ui-greeter-deps"
install -Dm644 src/org.gdmuigreeter.userstore.policy \
               "$ROOT/usr/share/polkit-1/actions/org.gdmuigreeter.userstore.policy"
install -Dm644 src/org.gdmuigreeter.uninstall.policy \
               "$ROOT/usr/share/polkit-1/actions/org.gdmuigreeter.uninstall.policy"
# fonts that come with the package (Google Fonts, SIL Open Font License)
for f in fonts/*.ttf fonts/OFL-*.txt; do
    install -Dm644 "$f" "$ROOT/usr/share/fonts/gdm-ui-greeter/$(basename "$f")"
done
install -Dm644 assets/default-forest.jpg \
               "$ROOT/usr/share/gdm-ui-greeter/background/default-forest.jpg"
install -Dm644 src/gdm-ui-greeter.desktop    "$ROOT/usr/share/xgreeters/gdm-ui-greeter.desktop"
install -Dm644 src/gdm-ui-greeter-settings.desktop \
               "$ROOT/usr/share/applications/gdm-ui-greeter-settings.desktop"
install -Dm644 src/gdm-ui-greeter-firstrun.desktop \
               "$ROOT/etc/xdg/autostart/gdm-ui-greeter-firstrun.desktop"
install -Dm644 examples/custom-animation-example.py \
               "$ROOT/usr/share/doc/$PKG/examples/custom-animation-example.py"
install -Dm644 README.md        "$ROOT/usr/share/doc/$PKG/README.md"
install -Dm644 debian/copyright "$ROOT/usr/share/doc/$PKG/copyright"

mkdir -p "$ROOT/DEBIAN"
SIZE=$(du -sk --exclude=DEBIAN "$ROOT" | cut -f1)
sed -e "s|@VERSION@|$VERSION|" -e "s|@MAINTAINER@|$MAINTAINER|" \
    debian/control.in > "$ROOT/DEBIAN/control"
echo "Installed-Size: $SIZE" >> "$ROOT/DEBIAN/control"
install -m755 debian/postinst debian/prerm debian/postrm "$ROOT/DEBIAN/"
find "$ROOT" -type d -exec chmod 755 {} +
( cd "$ROOT" && find . -path ./DEBIAN -prune -o -type f -printf '%P\n' \
    | sort | xargs md5sum > DEBIAN/md5sums )

dpkg-deb --root-owner-group --build "$ROOT" "$OUT"
echo "Built $OUT"
