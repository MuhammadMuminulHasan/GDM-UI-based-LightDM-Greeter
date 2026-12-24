# GDM-UI-based LightDM Greeter

A [LightDM](https://github.com/canonical/lightdm) login screen with a GDM-style
look: a large avatar, a welcome screen that slides away and a clean top panel.
It has GDM's design without GDM's weight: one small GTK3 program in Python, with
its own settings window.

> Tested on **Debian 13 with XFCE**. Support for other distributions and
> desktops is **experimental**.

## Screenshots

### Dark theme

| Welcome screen | Login screen |
|---|---|
| ![Welcome screen](screenshots/welcome-dark.png) | ![Login screen](screenshots/login-dark.png) |

### Light theme

| Welcome screen | Login screen |
|---|---|
| ![Welcome screen](screenshots/welcome-light.png) | ![Login screen](screenshots/login-light.png) |

### Settings

| Look & feel | Welcome screen |
|---|---|
| ![Look & feel](screenshots/settings-look.png) | ![Welcome screen](screenshots/settings-welcome.png) |

| Login screen | Animations |
|---|---|
| ![Login screen](screenshots/settings-login.png) | ![Animations](screenshots/settings-animations.png) |

| Authentication methods | Accessibility |
|---|---|
| ![Authentication methods](screenshots/settings-auth.png) | ![Accessibility](screenshots/settings-accessibility.png) |

![System page](screenshots/settings-system.png)

## Features

- **Welcome screen:** clock, date, weather, weekday, text boxes and a news headline, placed where you like.
- **Login screen:** avatar, user list, top panel, and per-user backgrounds (single picture or slideshow).
- **Themes and colours:** dark, light or by time of day; text colours taken from the wallpaper.
- **Animations:** screen transitions and loading animations, including your own.
- **Login methods:** password, PIN, fingerprint, face and security key.
- **Accessibility:** high contrast, large text, large cursor, screen reader (Orca or your own command) and on-screen keyboard (Onboard, Matchbox, xvkbd or your own command). Matchbox has no number keys in its default layout.
- **Settings window:** live preview, search, backup and restore, software update and uninstall.
- **Safe fallback:** if the greeter fails to start, `lightdm-gtk-greeter` is used.

## Install

Download the package from the [Releases page](https://github.com/MuhammadMuminulHasan/GDM-UI-based-LightDM-Greeter/releases). LightDM itself and every other
requirement (including `lightdm-gtk-greeter`, the fallback) are installed
automatically as dependencies, so a computer without LightDM works too.

**Debian, Ubuntu, Linux Mint and other `.deb` systems:**

```
sudo apt install ./GDM-UI-based-LightDM-Greeter.deb
```

**Fedora and other `.rpm` systems:**

```
sudo dnf install ./GDM-UI-based-LightDM-Greeter.rpm
```

**Arch Linux** (experimental):

```
sudo pacman -U ./GDM-UI-based-LightDM-Greeter.pkg.tar.zst
```

(or build it yourself from the AUR files: `cd aur && makepkg -si`; this needs the release tag on GitHub)

**Other distributions** (experimental):

| System | How |
|---|---|
| Any | `tar xf GDM-UI-based-LightDM-Greeter.tar.gz`, then `sudo ./setup.sh` |
| openSUSE | `sudo zypper install ./GDM-UI-based-LightDM-Greeter-openSUSE.rpm` |
| Slackware | `sudo installpkg gdm-ui-based-lightdm-greeter-*.txz` |
| Alpine | `abuild -r` in `packaging/alpine/` |
| Void | copy `packaging/void/*` into `void-packages/srcpkgs/`, then `./xbps-src pkg` |
| Gentoo | copy `packaging/gentoo/x11-misc` into a local overlay, `ebuild ... manifest`, `emerge` |
| NixOS | import `packaging/nix/module.nix` |

PIN, fingerprint, face and security-key login are written for the PAM layout of
Debian, Fedora, Arch, openSUSE and similar systems. They are tested on real
hardware on Debian only; on other systems they are **experimental**. On Fedora, SELinux may block them (the password keeps
working; see `sudo ausearch -m avc -ts recent`). Keep a text console
(`Ctrl+Alt+F2`) at hand when you first turn one on. Besides the password, each method needs extra software (the settings program offers to install what the distribution has): **PIN** nothing; **fingerprint** `fprintd` and its PAM module; **security key** `pam-u2f` and `pamu2fcfg`; **face** the Python packages `face_recognition` (with `dlib`), `opencv` and `numpy` (Debian has no `face_recognition` package, so install it yourself), plus `v4l-utils` to recognise infrared cameras. On NixOS the methods are chosen with `services.gdmUiGreeter.loginMethods`.

(Use `apt install` / `dnf install`, not `dpkg -i` / `rpm -i`: only the first
two fetch the dependencies. If the installer asks which display manager to
use by default, choose `lightdm`.)

The fonts **Quicksand** and **Comfortaa** (Google Fonts, SIL Open Font
License) are installed system-wide with the package, so every program,
including the settings program's font pickers, can use them. They are not
built into the greeter itself.

**It is not active after installation.** LightDM keeps using its own default
greeter until you activate this one. Activating replaces that default greeter
with this one.

| Command | What it does |
|---|---|
| `sudo gdm-ui-greeter-activate` | use this greeter (from the next login screen) |
| `sudo gdm-ui-greeter-restore` | back to LightDM's default greeter |
| `gdm-ui-greeter-test --demo` | preview in a normal window (password: `demo`) |
| `gdm-ui-greeter-test` | real test in a full-screen test window (needs `xserver-xephyr`; run it **without** sudo): log in with your real password, nothing is changed. If the real test started from the settings program cannot start, the static preview opens instead and says why |
| `sudo gdm-ui-greeter-uninstall` | remove everything (see *Uninstall* below) |
| `gdm-ui-greeter-settings` | settings program (sidebar with grouped pages); its **Activate & test** page opens by itself the first time. Live preview follows every change as you make it; static preview has a Reload button; only one preview/test window at a time |

**After activating (or restoring), reboot**: logging out or locking the screen is not enough, because LightDM reads its settings only when it starts.

If the screen ever breaks: press `Ctrl+Alt+F2`, log in and run
`sudo gdm-ui-greeter-restore`. Removing the package also restores LightDM's
default greeter automatically.

## Update

Open **Settings > System > Maintenance**. It checks GitHub for a newer release;
if there is one, **Update now** downloads it, verifies its checksum and installs
it. Alpine, Void, Gentoo and NixOS are updated by hand.

## Notes on privacy and permissions

- **Updates:** opening the Maintenance page contacts GitHub to look for a newer release.

- **If a picture does not show**: the login screen writes the reason to `/var/log/lightdm/seat0-greeter.log` (look for `file not used:`). Every *Apply* and every package install also repairs the owner and permissions of `/usr/share/gdm-ui-greeter` (root-owned, 755 for folders, 644 for files); a caller's umask can no longer leave a folder group-writable, which the login screen refuses.

- **Security key login (optional).** A FIDO2 / U2F key can sign you in with a touch (Authentication methods > Security key; needs `libpam-u2f` and `pamu2fcfg`). The password always works. Anyone who holds the key can sign in, so remove it if it is lost.
- **Only root-owned files are used.** The login screen opens a picture (background, avatar, default avatar) only if the file belongs to root, nobody else can change it and all folders above it belong to root too. Every file chosen in the settings program is copied by a root helper into its own system-wide folder: `/usr/share/gdm-ui-greeter/background`, `/avatar` or `/animation` (system-wide choices) or `/var/lib/gdm-ui-greeter/users/<name>/` (a person's own choices, saved through polkit with that person's **own** password; the helper reads the files with the person's rights, checks type and size, and never trusts anything). A picture in a home folder (for example `~/.face`) is not used.

- **Weather** (optional): the city name you type is sent to
  [open-meteo.com](https://open-meteo.com). Nothing is sent unless you enable it.
- **Wi-Fi and sound switches** (optional): the login screen runs as the `lightdm`
  user. To flip these two switches the package installs
  `/etc/sudoers.d/gdm-ui-greeter`, which lets *only* that user run five fixed
  commands of `/usr/lib/gdm-ui-greeter/gdm-ui-greeter-hw` (`wifi on|off`,
  `sound on|off|status`). Wi-Fi uses the kernel's rfkill switch, sound uses ALSA
  `amixer`. No network or volume controls, no NetworkManager or PulseAudio.
- **Per-user backgrounds** are kept in `/var/lib/gdm-ui-greeter/users/<name>/`
  (readable by the login screen). The greeter ignores a folder that does not
  belong to the user it is named after.

## Files

| Path | Purpose |
|---|---|
| `/usr/bin/gdm-ui-greeter` | the greeter |
| `/usr/bin/gdm-ui-greeter-settings` | settings program |
| `/usr/bin/gdm-ui-greeter-{activate,restore,test}` | activate / restore / test commands |
| `/usr/bin/gdm-ui-greeter-uninstall` | removes the greeter completely |
| `/usr/lib/gdm-ui-greeter/` | settings writer, setup and uninstall helpers, Wi-Fi/sound helper |
| `/usr/share/fonts/gdm-ui-greeter/` | the Quicksand and Comfortaa fonts, with their licenses |
| `/etc/lightdm/gdm-ui-greeter.conf` | saved settings (created by the settings program) |
| `/etc/lightdm/lightdm.conf.d/60-gdm-ui-greeter.conf` | exists only while activated |
| `/var/lib/gdm-ui-greeter/users/` | per-user backgrounds and login pictures |
| `~/.cache/gdm-ui-greeter/last-user` | last user (in the login screen's own home) |

## Uninstall

Either open the **Maintenance** page of the settings program and follow its two
steps (1. Deactivate, 2. **Uninstall...**: it asks you to confirm, then asks
for the administrator password, closes the window and removes everything in
the background), or copy the one-line command from that page into a terminal:

```
sudo gdm-ui-greeter-restore && sudo gdm-ui-greeter-uninstall
```

or, when the greeter is not active, just:

```
sudo gdm-ui-greeter-uninstall
```

This removes the package, the programs that were installed only for it (the
install keeps a list; LightDM, anything you installed yourself and anything
other packages still need are never removed; `--keep-deps` keeps them all),
the saved settings, every person's login picture
and background, the sudo rule, the first-run marks and the Quicksand and
Comfortaa fonts that came with it, and puts LightDM's default greeter back.
(A plain `sudo apt remove gdm-ui-based-lightdm-greeter` or
`sudo dnf remove gdm-ui-based-lightdm-greeter` removes the program and
restores the default greeter, but keeps the saved settings on `apt`.)

**Restart the computer afterwards, and do not log out before that:**
LightDM remembers the greeter it started with until it starts again. The
background run writes a log to `/var/log/gdm-ui-greeter-uninstall.log`.

## Build the packages yourself

```
./build-deb.sh        # needs dpkg-deb; creates GDM-UI-based-LightDM-Greeter.deb
./build-rpm.sh        # needs rpmbuild; creates GDM-UI-based-LightDM-Greeter.rpm
```

Both read the version and maintainer from the top of `build-deb.sh`. The Arch
files are in `aur/` (set `pkgver` there too). All of them copy files with
`install.sh`. The two
fonts are kept in `fonts/` (from the
[Google Fonts](https://github.com/google/fonts) repository, SIL OFL 1.1).

## License

The greeter is MIT, see `LICENSE`. The fonts Quicksand and Comfortaa keep
their own license, the SIL Open Font License 1.1 (`fonts/OFL-*.txt`).
