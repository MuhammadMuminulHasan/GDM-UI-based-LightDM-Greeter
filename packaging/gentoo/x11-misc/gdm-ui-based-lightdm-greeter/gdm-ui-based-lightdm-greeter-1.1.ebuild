# Copyright 2026 Muhammad Muminul Hasan
# Distributed under the terms of the MIT license

EAPI=8

DESCRIPTION="GDM-style LightDM greeter that stays light on resources"
HOMEPAGE="https://github.com/MuhammadMuminulHasan/GDM-UI-based-LightDM-Greeter"
SRC_URI="https://github.com/MuhammadMuminulHasan/GDM-UI-based-LightDM-Greeter/archive/refs/tags/v${PV}.tar.gz -> ${P}.tar.gz"
S="${WORKDIR}/GDM-UI-based-LightDM-Greeter-${PV}"

LICENSE="MIT OFL-1.1"
SLOT="0"
KEYWORDS="~amd64 ~arm64"

RDEPEND="
	x11-misc/lightdm[introspection]
	x11-misc/lightdm-gtk-greeter
	dev-lang/python
	dev-python/pygobject[cairo]
	dev-python/pycairo
	x11-libs/gtk+:3[introspection]
	sys-libs/pam
	sys-auth/polkit
	app-admin/sudo
	app-misc/ca-certificates
	media-libs/fontconfig
	x11-apps/xsetroot
	x11-misc/picom
"

src_install() {
	sh ./install.sh "${ED}" || die
}

pkg_postinst() {
	if [[ -n ${REPLACING_VERSIONS} ]]; then
		"${EROOT}"/usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup upgrade
	else
		"${EROOT}"/usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup
	fi
}

pkg_prerm() {
	if [[ -z ${REPLACED_BY_VERSION} ]]; then
		"${EROOT}"/usr/lib/gdm-ui-greeter/gdm-ui-greeter-pin disable
		for h in fp face key; do "${EROOT}"/usr/lib/gdm-ui-greeter/gdm-ui-greeter-${h} disable-all; done
		rm -f "${EROOT}"/etc/lightdm/lightdm.conf.d/60-gdm-ui-greeter.conf
	fi
}
