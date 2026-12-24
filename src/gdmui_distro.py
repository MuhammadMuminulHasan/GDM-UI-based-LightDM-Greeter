"""What differs between distributions when an extra program is installed:
package names and package manager commands. No GTK."""
import glob
import os
import shlex
import shutil


def family(root="/", which=shutil.which):
    if os.path.exists(os.path.join(root, "etc/NIXOS")):
        return "nixos"
    if os.path.exists(os.path.join(root, "etc/slackware-version")):
        return "slackware"
    for tool, name in (("apt-get", "debian"), ("dnf", "fedora"),
                       ("zypper", "suse"), ("pacman", "arch"),
                       ("apk", "alpine"), ("xbps-install", "void"),
                       ("emerge", "gentoo")):
        if which(tool):
            return name
    return "other"


# feature: the packages that give it (a feature not listed: same name)
_COMMON = {"fprintd": ["fprintd"], "u2f": ["pam-u2f"],
           "xephyr": ["xorg-server-xephyr"], "polkit": ["polkit"]}
NAMES = {
    "debian": {"fprintd": ["fprintd", "libpam-fprintd"],
               "u2f": ["libpam-u2f", "pamu2fcfg"],
               "xephyr": ["xserver-xephyr"], "polkit": ["pkexec"]},
    "fedora": {"fprintd": ["fprintd", "fprintd-pam"],
               "u2f": ["pam-u2f", "pamu2fcfg"],
               "xephyr": ["xorg-x11-server-Xephyr"]},
    "suse": {"fprintd": ["fprintd", "fprintd-pam"], "u2f": ["pam_u2f"],
             "xephyr": ["xorg-x11-server-extra"]},
    "arch": {},
    "alpine": {"fprintd": ["fprintd", "fprintd-pam"]},
    "void": {},
    "gentoo": {"orca": ["app-accessibility/orca"],
               "onboard": ["app-accessibility/onboard"],
               "fprintd": ["sys-auth/fprintd"], "u2f": ["sys-auth/pam_u2f"],
               "xephyr": ["x11-base/xorg-server"],
               "polkit": ["sys-auth/polkit"]},
    "slackware": {"xephyr": ["xorg-server-xephyr"]},
    "nixos": {"u2f": ["pam_u2f"], "xephyr": ["xorg.xorgserver"]},
}

def has_package(what, fam=None):
    """False for an alternative this family is not known to package."""
    fam = fam or family()
    return what not in ALT_PACKAGES or fam in ALT_PACKAGES[what]


# family: (install, reinstall, remove); None = no one-click install there
COMMANDS = {
    "debian": (["apt-get", "install", "-y"],
               ["apt-get", "install", "--reinstall", "-y"],
               ["apt-get", "remove", "-y"]),
    "fedora": (["dnf", "install", "-y"], ["dnf", "reinstall", "-y"],
               ["dnf", "remove", "-y"]),
    "suse": (["zypper", "--non-interactive", "install"],
             ["zypper", "--non-interactive", "install", "-f"],
             ["zypper", "--non-interactive", "remove"]),
    "arch": (["pacman", "-S", "--noconfirm"], ["pacman", "-S", "--noconfirm"],
             ["pacman", "-R", "--noconfirm"]),
    "alpine": (["apk", "add"], ["apk", "fix"], ["apk", "del"]),
    "void": (["xbps-install", "-Sy"], ["xbps-install", "-fy"],
             ["xbps-remove", "-y"]),
    "gentoo": None,       # builds from source and may need USE flags
    "slackware": None,    # SlackBuilds.org, by hand
    "nixos": None,        # declared in configuration.nix
}

# the line shown to copy
SHOWN = {"debian": "sudo apt install %s", "fedora": "sudo dnf install %s",
         "suse": "sudo zypper install %s", "arch": "sudo pacman -S %s",
         "alpine": "sudo apk add %s", "void": "sudo xbps-install -S %s",
         "gentoo": "sudo emerge --ask %s", "slackware": "sudo sbopkg -i \"%s\"",
         "nixos": "environment.systemPackages = with pkgs; [ %s ];",
         "other": "install with your package manager: %s"}


def names(what, fam=None):
    fam = fam or family()
    if fam in ALT_PACKAGES.get(what, {}):
        return [ALT_PACKAGES[what][fam]]
    return list(NAMES.get(fam, {}).get(what) or _COMMON.get(what) or [what])


def shown(what, fam=None):
    fam = fam or family()
    if fam == "gentoo" and what == "onboard":
        return GENTOO_ONBOARD          # not in Gentoo's own repository
    if fam == "nixos" and what in NIXOS_OPTION:
        return NIXOS_OPTION[what]
    return SHOWN[fam] % " ".join(names(what, fam))


# Onboard comes from the gentoo-unity7 overlay: add it, accept the testing
# keyword for this one package, then install.
GENTOO_ONBOARD = (
    "sudo emerge --ask --noreplace app-eselect/eselect-repository dev-vcs/git"
    " && sudo eselect repository enable gentoo-unity7"
    " && sudo emaint sync -r gentoo-unity7"
    " && sudo mkdir -p /etc/portage/package.accept_keywords"
    " && echo \"app-accessibility/onboard::gentoo-unity7 ~$(portageq envvar ARCH)\""
    " | sudo tee /etc/portage/package.accept_keywords/onboard"
    " && sudo emerge --ask app-accessibility/onboard::gentoo-unity7")

# options of packaging/nix/module.nix
NIXOS_OPTION = {"orca": "services.gdmUiGreeter.screenReader = true;",
                "onboard": "services.gdmUiGreeter.onScreenKeyboard = true;"}


def note(what, fam=None, which=shutil.which):
    """Something to know before the shown command works, or ""."""
    fam = fam or family()
    if fam == "slackware":
        tool = which("sbopkg") or os.path.exists("/usr/sbin/sbopkg")
        first = ("" if tool else
                 "sbopkg is not installed. Get its package from sbopkg.org, "
                 "install it with installpkg, then run: sudo sbopkg -r. ")
        return first + ("sbopkg does not fetch dependencies by itself: see the "
                        "program's page on SlackBuilds.org.")
    if fam == "gentoo" and what == "onboard":
        return ("This adds a third-party overlay. Portage may ask for more "
                "USE flag or keyword changes.")
    if fam == "nixos":
        return ("Add the line to configuration.nix, then run: "
                "sudo nixos-rebuild switch")
    return ""


# ----- accessibility programs a person can choose between -----
# kind: {id: (name shown, command)}; "custom" uses the person's own command
# xvkbd on a login screen: -secure (no starting of other programs from its
# keys) and no completion panel, which would show the typed password
_XVKBD_SAFE = ["-secure", "-xrm", "XVkbd.integrateCompletionPanel: False"]
PROGRAMS = {
    "keyboard": {"onboard": ("Onboard", ["onboard"]),
                 "matchbox": ("Matchbox keyboard", ["matchbox-keyboard", "--xid"]),
                 "xvkbd": ("xvkbd", ["xvkbd", "-xtest", "-compact",
                                     "-geometry", "-0-0"] + _XVKBD_SAFE)},
    "reader": {"orca": ("Orca", ["orca"])},
}
# families known to carry an alternative in their own repositories
ALT_PACKAGES = {
    "matchbox": {"debian": "matchbox-keyboard", "fedora": "matchbox-keyboard",
                 "alpine": "matchbox-keyboard",
                 "gentoo": "x11-misc/matchbox-keyboard"},
    "xvkbd": {"debian": "xvkbd", "fedora": "xvkbd", "suse": "xvkbd",
              "void": "xvkbd", "gentoo": "x11-misc/xvkbd"},
}


def program_argv(kind, chosen, custom="", which=shutil.which):
    """The command to start, or None when it is not installed."""
    if chosen == "custom":
        try:
            argv = shlex.split(custom or "")
        except ValueError:
            return None
    else:
        known = PROGRAMS[kind]
        argv = list(known.get(chosen, next(iter(known.values())))[1])
    return argv if argv and which(argv[0]) else None


def program_name(kind, chosen, custom=""):
    if chosen == "custom":
        words = (custom or "").split()
        return os.path.basename(words[0]) if words else "?"
    known = PROGRAMS[kind]
    return known.get(chosen, next(iter(known.values())))[0]


def pam_module(name, root="/"):
    """Is this PAM module on the system? NixOS keeps them in its store and the
    greeter's module.nix names them there, so there is nothing to look for."""
    if family(root) == "nixos":
        return True
    dirs = ("usr/lib/*/security", "usr/lib/security", "usr/lib64/security",
            "lib/*/security", "lib/security", "lib64/security")
    return any(glob.glob(os.path.join(root, d, name)) for d in dirs)


def command(action, pkgs, fam=None):
    """The same as argv(), for package names that are already known."""
    fam = fam or family()
    cmds = COMMANDS.get(fam)
    if not cmds:
        return None
    cmd = cmds[("install", "reinstall", "remove").index(action)]
    env = (["env", "DEBIAN_FRONTEND=noninteractive"] if fam == "debian" else [])
    return env + cmd + list(pkgs)


def argv(action, what, fam=None):
    """Command without a terminal, or None where it must be done by hand."""
    fam = fam or family()
    return command(action, names(what, fam), fam)


if __name__ == "__main__":          # used by the install scripts
    for feature in ("orca", "onboard", "fprintd", "u2f", "xephyr"):
        print("  %-8s %s" % (feature, shown(feature)))
