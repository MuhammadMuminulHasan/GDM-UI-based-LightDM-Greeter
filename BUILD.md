# Building the packages

Run everything from this folder. Version: `VERSION` at the top of
`build-deb.sh` (also set it in the recipes under `aur/` and `packaging/`).

## Built directly here

| Package | Needs | Command | Result |
|---|---|---|---|
| Debian, Ubuntu, Mint | `dpkg-deb` | `sh build-deb.sh` | `GDM-UI-based-LightDM-Greeter.deb` |
| Fedora | `rpmbuild` | `sh build-rpm.sh` | `GDM-UI-based-LightDM-Greeter.rpm` |
| openSUSE | `rpmbuild` | `sh build-rpm.sh suse` | `...-openSUSE.rpm` |
| Any (tar.gz) | `tar` | `sh build-tar.sh` | `GDM-UI-based-LightDM-Greeter.tar.gz` |
| Slackware | `tar`, `xz` | `sh packaging/slackware/gdm-ui-based-lightdm-greeter.SlackBuild` | `...-noarch-1.txz` |

On Debian, `sudo apt install dpkg-dev rpm xz-utils` is enough for all five.

## Built on the distribution itself

These download the source of tag `v1.1.1` from GitHub, so push the tag first
(the NixOS one uses this folder and does not).

**Arch** (on Arch, as an ordinary user, needs `base-devel`):

    cd aur
    updpkgsums            # from pacman-contrib
    makepkg -s

**Alpine** (needs `alpine-sdk` and a signing key: `abuild-keygen -a -i`):

    cd packaging/alpine
    abuild checksum
    abuild -r

**Void** (in a clone of void-packages, after `./xbps-src binary-bootstrap`):

    cp -r <this folder>/packaging/void/gdm-ui-based-lightdm-greeter srcpkgs/
    # put the sha256 of the v1.1.1 tarball in the template (xgensum -i)
    ./xbps-src pkg gdm-ui-based-lightdm-greeter

**Gentoo** (in a local overlay, made once with
`eselect repository create local`):

    cp -r packaging/gentoo/x11-misc /var/db/repos/local/
    cd /var/db/repos/local/x11-misc/gdm-ui-based-lightdm-greeter
    ebuild gdm-ui-based-lightdm-greeter-1.1.ebuild manifest
    emerge --ask x11-misc/gdm-ui-based-lightdm-greeter

**NixOS**: there is no package file to make. In `configuration.nix`:

    imports = [ /path/to/this/folder/packaging/nix/module.nix ];
    services.gdmUiGreeter = {
      enable = true;
      loginMethods = [ "pin" ];
      screenReader = true;
      onScreenKeyboard = true;
    };

then `sudo nixos-rebuild switch`.

## All at once on GitHub

Push a tag `v1.1.1`: the workflow builds the deb, both rpm files, tar.gz, txz
and the Arch package and puts them in the release.

The Arch, Alpine, Void, Gentoo and NixOS recipes are experimental.
