#!/bin/sh
# Installs the greeter from the .tar.gz on any distribution:  sudo ./setup.sh
# Remove it later with:  sudo gdm-ui-greeter-uninstall
set -e
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "Run with: sudo ./setup.sh"; exit 1; }
command -v lightdm >/dev/null 2>&1 || [ -x /usr/sbin/lightdm ] || {
    echo "Install LightDM and lightdm-gtk-greeter first."; exit 1; }
python3 -c 'import gi, cairo; gi.require_version("Gtk", "3.0"); gi.require_version("LightDM", "1"); from gi.repository import Gtk, LightDM' || {
    echo "Also needed: Python GObject, pycairo, GTK 3 and LightDM introspection data."
    exit 1; }
sh ./install.sh /
/usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup
echo "Optional programs for this system:"
python3 /usr/lib/gdm-ui-greeter/gdmui_distro.py
