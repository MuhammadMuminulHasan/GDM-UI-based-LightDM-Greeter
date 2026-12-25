# Built by build-rpm.sh (not by hand): it passes  --define "srcdir <folder>"
# and  --define "ver <version>".
%global debug_package %{nil}
%global __brp_python_bytecompile %{nil}
%global _python_bytecompile_extra 0

Name:           gdm-ui-based-lightdm-greeter
Version:        %{?ver}%{!?ver:1.1.1}
Release:        1%{?dist}
Summary:        GDM-style LightDM greeter that stays light on resources
License:        MIT AND OFL-1.1
BuildArch:      noarch
URL:            https://github.com/MuhammadMuminulHasan/GDM-UI-based-LightDM-Greeter
Packager:       Muhammad Muminul Hasan <mumindk09@gmail.com>

Requires:       lightdm
Requires:       lightdm-gtk
Requires:       lightdm-gobject
Requires:       python3
Requires:       python3-gobject
Requires:       python3-cairo
Requires:       gtk3
Requires:       gdk-pixbuf2
Requires:       pango
Requires:       polkit
Requires:       sudo
Requires:       fontconfig
Requires:       util-linux
Requires:       /usr/bin/xsetroot
Requires:       (picom or xcompmgr)
Recommends:     xorg-x11-server-Xephyr
Recommends:     alsa-utils
Recommends:     procps-ng
Suggests:       v4l-utils
Suggests:       onboard
Suggests:       orca
Suggests:       fprintd-pam
Suggests:       pam-u2f
Suggests:       pamu2fcfg

%description
A LightDM greeter with a large avatar, a welcome screen and a clean top
panel, in the spirit of GDM's login screen but built as one small GTK3
window instead of a whole GNOME Shell session.

Features: per-user backgrounds (picture or slideshow), optional weather,
battery, Wi-Fi and sound switches, accessibility menu, soft animations that
can each be switched off, and a settings program. The fonts Quicksand and
Comfortaa (SIL Open Font License) are installed system-wide with it.

It is not active after installation. Run "sudo gdm-ui-greeter-activate" to
replace LightDM's default greeter, "sudo gdm-ui-greeter-restore" to go back
and "sudo gdm-ui-greeter-uninstall" to remove everything.

%prep

%build
# nothing to compile

%install
sh %{srcdir}/install.sh %{buildroot}

%files
%license %{_datadir}/licenses/%{name}/LICENSE
%{_datadir}/doc/%{name}/
%{_bindir}/gdm-ui-greeter*
/usr/lib/gdm-ui-greeter/
%{_sysconfdir}/xdg/autostart/gdm-ui-greeter-cursor.desktop
%{_sysconfdir}/xdg/autostart/gdm-ui-greeter-firstrun.desktop
%{_datadir}/xgreeters/gdm-ui-greeter.desktop
%{_datadir}/applications/gdm-ui-greeter-settings.desktop
%{_datadir}/polkit-1/actions/org.gdmuigreeter.*.policy
%{_datadir}/fonts/gdm-ui-greeter/
%{_datadir}/gdm-ui-greeter/

%post
if [ "$1" -gt 1 ]; then
    /usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup upgrade || :
else
    /usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup || :
fi

%preun
if [ "$1" -eq 0 ]; then
    /usr/lib/gdm-ui-greeter/gdm-ui-greeter-pin disable || :
    for h in fp face key; do /usr/lib/gdm-ui-greeter/gdm-ui-greeter-$h disable-all || :; done
    # never leave LightDM pointing at a greeter that is about to disappear
    if [ -f /etc/lightdm/lightdm.conf.d/60-gdm-ui-greeter.conf ]; then
        rm -f /etc/lightdm/lightdm.conf.d/60-gdm-ui-greeter.conf
        echo "LightDM's default greeter has been restored."
        echo "Restart the computer before you log out: LightDM still"
        echo "remembers the old greeter until it starts again."
    fi
fi
exit 0

%postun
if [ "$1" -eq 0 ]; then
    rm -f /etc/sudoers.d/gdm-ui-greeter /etc/lightdm/gdm-ui-greeter.conf /etc/lightdm/gdm-ui-greeter-style.json /etc/lightdm/gdm-ui-greeter-root-pin
    rm -rf /var/lib/gdm-ui-greeter /usr/share/gdm-ui-greeter
    LH=$(getent passwd lightdm 2>/dev/null | cut -d: -f6)
    for d in "$LH/.cache/gdm-ui-greeter" /root/.config/gdm-ui-greeter \
             /home/*/.config/gdm-ui-greeter; do
        if [ -n "$d" ] && [ -d "$d" ] && [ "$(basename "$d")" = gdm-ui-greeter ]; then
            rm -rf "$d"
        fi
    done
    command -v fc-cache >/dev/null 2>&1 && fc-cache -f >/dev/null 2>&1
fi
exit 0

%changelog
* Fri Dec 25 2026 Muhammad Muminul Hasan <mumindk09@gmail.com> - 1.1.1-1
- Version 1.1.1

* Wed Dec 23 2026 Muhammad Muminul Hasan <mumindk09@gmail.com> - 1.1-1
- Version 1.1

* Sat Dec 19 2026 Muhammad Muminul Hasan <mumindk09@gmail.com> - 1.0-1
- First release
