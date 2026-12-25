#!/bin/sh
# Builds GDM-UI-based-LightDM-Greeter.tar.gz (install with: sudo ./setup.sh).
set -e
cd "$(dirname "$0")"
tar --owner=0 --group=0 --exclude='*.deb' --exclude='*.rpm' --exclude='*.txz' \
    --exclude='*.tar.gz' --exclude=__pycache__ --transform 's,^,GDM-UI-based-LightDM-Greeter-1.1.1/,' \
    -czf GDM-UI-based-LightDM-Greeter.tar.gz setup.sh install.sh LICENSE README.md CHANGELOG.md \
    src fonts assets examples po debian/copyright
echo "Built GDM-UI-based-LightDM-Greeter.tar.gz"
