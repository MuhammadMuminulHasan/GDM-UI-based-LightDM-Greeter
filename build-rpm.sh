#!/bin/sh
# Builds GDM-UI-based-LightDM-Greeter.rpm (noarch, for Fedora and other RPM
# systems) from this folder. Needs rpmbuild (Fedora: sudo dnf install
# rpm-build; Debian/Ubuntu: sudo apt install rpm).
# The version is read from build-deb.sh, so both packages always match.
set -e
cd "$(dirname "$0")"
HERE=$(pwd)
VERSION=$(sed -n 's/^VERSION="\(.*\)"/\1/p' build-deb.sh)
OUT=GDM-UI-based-LightDM-Greeter.rpm
SPEC=rpm/gdm-ui-based-lightdm-greeter.spec
if [ "$1" = suse ]; then          # ./build-rpm.sh suse : for openSUSE
    OUT=GDM-UI-based-LightDM-Greeter-openSUSE.rpm
    SPEC=rpm/opensuse.spec
fi
TOP=$(mktemp -d)
trap 'rm -rf "$TOP"' EXIT
rpmbuild -bb --target noarch \
    --define "_topdir $TOP" \
    --define "srcdir $HERE" \
    --define "ver $VERSION" \
    --define "_buildhost localhost" \
    "$SPEC"
cp "$TOP"/RPMS/noarch/*.rpm "$OUT"
echo "Built $OUT"
