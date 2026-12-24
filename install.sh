#!/bin/sh
# Copies every file of the greeter into a folder. All packages (.deb, .rpm,
# Arch) use this one list.   Usage: ./install.sh DESTDIR
# (Installing by hand:  sudo ./install.sh / && sudo /usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup)
set -e
[ -n "$1" ] || { echo "Usage: $0 DESTDIR"; exit 2; }
DESTDIR=${1%/}
cd "$(dirname "$0")"
PKG=gdm-ui-based-lightdm-greeter

install -Dm755 src/gdm-ui-greeter            "$DESTDIR/usr/bin/gdm-ui-greeter"
install -Dm755 src/gdm-ui-greeter-settings   "$DESTDIR/usr/bin/gdm-ui-greeter-settings"
install -Dm755 src/gdm-ui-greeter-activate   "$DESTDIR/usr/bin/gdm-ui-greeter-activate"
install -Dm755 src/gdm-ui-greeter-restore    "$DESTDIR/usr/bin/gdm-ui-greeter-restore"
install -Dm755 src/gdm-ui-greeter-test       "$DESTDIR/usr/bin/gdm-ui-greeter-test"
install -Dm755 src/gdm-ui-greeter-apply      "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-apply"
install -Dm755 src/gdm-ui-greeter-hw         "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-hw"
install -Dm755 src/gdm-ui-greeter-session-cursor \
               "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-session-cursor"
install -Dm755 src/gdm-ui-greeter-session-cursor.py \
               "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-session-cursor.py"
install -Dm644 src/gdm-ui-greeter-cursor.desktop \
               "$DESTDIR/etc/xdg/autostart/gdm-ui-greeter-cursor.desktop"
install -Dm644 src/gdmui_distro.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_distro.py"
install -Dm644 src/gdmui_pam.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_pam.py"
install -Dm644 src/gdmuicommon.py             "$DESTDIR/usr/lib/gdm-ui-greeter/gdmuicommon.py"
install -Dm644 src/gdmui_widgets.py           "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_widgets.py"
install -Dm644 src/gdmui_i18n.py       "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_i18n.py"
install -Dm644 src/gdmui_stylepages.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_stylepages.py"
install -Dm644 src/gdmui_sidepreview.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_sidepreview.py"
install -Dm644 src/gdmui_responsive.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_responsive.py"
install -Dm644 src/gdmui_panelview.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_panelview.py"
install -Dm644 src/gdmui_history.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_history.py"
install -Dm644 src/gdmui_face.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_face.py"
install -Dm644 src/gdmui_search.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_search.py"
install -Dm644 src/gdmui_drawers.py    "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_drawers.py"
install -Dm644 src/gdmui_cards.py      "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_cards.py"
install -Dm644 src/gdmui_backup.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_backup.py"
for f in src/gu_style/*.py; do   #  style engine
    install -Dm644 "$f" "$DESTDIR/usr/lib/gdm-ui-greeter/gu_style/$(basename "$f")"
done
install -Dm755 src/gdm-ui-greeter-userstore   "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-userstore"
install -Dm755 src/gdm-ui-greeter-uninstall  "$DESTDIR/usr/bin/gdm-ui-greeter-uninstall"
install -Dm755 src/gdm-ui-greeter-setup      "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup"
install -Dm755 src/gdm-ui-greeter-deps       "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-deps"
install -Dm644 src/org.gdmuigreeter.userstore.policy \
               "$DESTDIR/usr/share/polkit-1/actions/org.gdmuigreeter.userstore.policy"
install -Dm644 src/org.gdmuigreeter.uninstall.policy \
               "$DESTDIR/usr/share/polkit-1/actions/org.gdmuigreeter.uninstall.policy"
install -Dm644 src/gdmui_update.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_update.py"
install -Dm755 src/gdm-ui-greeter-update "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-update"
install -Dm644 src/org.gdmuigreeter.update.policy "$DESTDIR/usr/share/polkit-1/actions/org.gdmuigreeter.update.policy"
install -Dm755 src/gdm-ui-greeter-pin "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-pin"
install -Dm755 src/gdm-ui-greeter-fp "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-fp"
install -Dm755 src/gdm-ui-greeter-face "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-face"
install -Dm644 src/gdmui_facematch.py "$DESTDIR/usr/lib/gdm-ui-greeter/gdmui_facematch.py"
install -Dm644 src/org.gdmuigreeter.face.policy "$DESTDIR/usr/share/polkit-1/actions/org.gdmuigreeter.face.policy"
install -Dm644 src/org.gdmuigreeter.fp.policy "$DESTDIR/usr/share/polkit-1/actions/org.gdmuigreeter.fp.policy"
install -Dm644 src/org.gdmuigreeter.pin.policy "$DESTDIR/usr/share/polkit-1/actions/org.gdmuigreeter.pin.policy"
install -Dm755 src/gdm-ui-greeter-key "$DESTDIR/usr/lib/gdm-ui-greeter/gdm-ui-greeter-key"
install -Dm644 src/org.gdmuigreeter.key.policy "$DESTDIR/usr/share/polkit-1/actions/org.gdmuigreeter.key.policy"
# fonts that come with the package (Google Fonts, SIL Open Font License)
for f in fonts/*.ttf fonts/OFL-*.txt; do
    install -Dm644 "$f" "$DESTDIR/usr/share/fonts/gdm-ui-greeter/$(basename "$f")"
done
install -Dm644 assets/default-forest.jpg \
               "$DESTDIR/usr/share/gdm-ui-greeter/background/default-forest.jpg"
install -Dm644 assets/default-forest-day.jpg \
               "$DESTDIR/usr/share/gdm-ui-greeter/background/default-forest-day.jpg"
install -Dm644 src/gdm-ui-greeter.desktop    "$DESTDIR/usr/share/xgreeters/gdm-ui-greeter.desktop"
install -Dm644 src/gdm-ui-greeter-settings.desktop \
               "$DESTDIR/usr/share/applications/gdm-ui-greeter-settings.desktop"
install -Dm644 src/gdm-ui-greeter-firstrun.desktop \
               "$DESTDIR/etc/xdg/autostart/gdm-ui-greeter-firstrun.desktop"
install -Dm644 examples/custom-animation-example.py \
               "$DESTDIR/usr/share/doc/$PKG/examples/custom-animation-example.py"
install -Dm644 README.md        "$DESTDIR/usr/share/doc/$PKG/README.md"
install -Dm644 debian/copyright "$DESTDIR/usr/share/doc/$PKG/copyright"

#  translations: put po/<lang>.po here (from po/gdm-ui-greeter.pot)
for po in po/*.po; do
    [ -f "$po" ] || continue
    d="$DESTDIR/usr/share/locale/$(basename "$po" .po)/LC_MESSAGES"
    mkdir -p "$d"; msgfmt -o "$d/gdm-ui-greeter.mo" "$po"
done
install -Dm644 LICENSE "$DESTDIR/usr/share/licenses/$PKG/LICENSE"
