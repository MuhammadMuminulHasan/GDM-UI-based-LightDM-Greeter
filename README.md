# GDM-UI-based LightDM Greeter

A [LightDM](https://github.com/canonical/lightdm) greeter (login screen) with a
GDM-style look: large avatar, a welcome screen that slides away, a clean top
panel. GDM's design, without GDM's weight: it is one small GTK3 window (Python),
not a GNOME Shell session.

Version 1.0 by Muhammad Muminul Hasan.

## Screenshots

![Welcome screen](screenshots/welcome.png)

![Login screen](screenshots/login.png)

![Settings](screenshots/settings.png)

## Screenshots

![Welcome screen](screenshots/welcome.png)

![Login screen](screenshots/login.png)

![Settings](screenshots/settings.png)

## Screenshots

![Welcome screen](screenshots/welcome.png)

![Login screen](screenshots/login.png)

![Settings](screenshots/settings.png)
Project page: <https://github.com/MuhammadMuminulHasan/GDM-UI-based-LightDM-Greeter>

> Tested on **Debian 13 with XFCE** only. Other distributions or desktops may
> work but are untested. The `.rpm` is built for Fedora-style systems and has
> not yet been tried on a real Fedora installation.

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
| `gdm-ui-greeter-test` | real test (if it cannot start, the settings program opens the static preview and explains why) in a test window (needs `xserver-xephyr`), log in with your real password; nothing is changed |
| `sudo gdm-ui-greeter-uninstall` | remove everything (see *Uninstall* below) |
| `gdm-ui-greeter-settings` | settings program (sidebar with grouped pages); its **Activate & test** page opens by itself the first time. Live preview follows every change as you make it; static preview has a Reload button; only one preview/test window at a time |

**After activating (or restoring), reboot**: logging out or locking the screen is not enough, because LightDM reads its settings only when it starts.

If the screen ever breaks: press `Ctrl+Alt+F2`, log in and run
`sudo gdm-ui-greeter-restore`. Removing the package also restores LightDM's
default greeter automatically.

## Features

- **Welcome screen** (the screen before the login box): add, remove and place items by percentage (X % / Y % of the screen, with a selectable anchor point per item: centre by default, or any corner or edge middle): clock (horizontal layout), clock (vertical layout: hours over minutes with an adjustable line gap, a date and view-only battery / Wi-Fi icons, each part placed on its own), text box (as many as you like), weather, weekday. Only the vertical clock is shown after installation. Slide or fade into the login box; the top panel appears only after the animation has finished
- **Quick news** item: one headline at a time from an RSS/Atom feed you choose (nothing is shown until you set a feed; the last headlines are kept for when the computer is offline; the feed's site is contacted)
- Own font, colour and size for every welcome-screen item, plus two groups for the password screen: bright text (user name, panel, selected user) and dim text (other users, hints)
- **Top panel items**, arranged like the XFCE panel's Items list: add, remove and order hostname, clock (many time/day formats), keyboard layout, desktop environment (one installed: plain name, several: menu), battery, Wi-Fi and sound switches, accessibility menu, power menu and text boxes; each on the left, in the centre (only one item) or on the right, placed from the edge inwards
- Battery, Wi-Fi and sound switches and the weather are not shown unless you add them
- Per-user background: one picture or a slideshow, fill / stretch / scale / center. Each user sets their own in *My login screen*, no admin password needed
- Settings pages: *Look & feel*, *Welcome screen*, *Login screen* (avatar, password box, user list), *Top panel*, *Font styling*, *Animations*, *Accessibility*, *My account*, *Activate & test*. The **Reload** button next to **Live preview** (bottom bar, always visible) refreshes an open preview with your current settings, so you need not switch tabs
- Starting values: avatar 180 px, user-list row 50 px, password box 230 px wide at 40 % opacity; the top panel height is adjustable (0 = automatic)
- General font, user-list row size and corner radius, password-box size, themes
- **Colour palette** tab: the text colours come from the background picture and change again whenever the background changes (slideshows too). Colour 1 = the most readable colour (contrast you choose, default 7:1), colour 2 = the picture's most characteristic (themed) colour made readable, colour 3 = a lighter tint of colour 2. Dim text is made from colour 1 (a little closer to the background, readability checked). You choose where the palette is used (panel, primary text, dim text, password box, welcome items), how strongly colour 1 leans to the theme colour, whether a too bright/dark picture is darkened/lightened a little (up to about half), and you may fix colours by hand. Colours you set yourself in Font styling, the panel or welcome items always win.
- Preview: a rebuilt live-preview window no longer takes the keyboard focus from the settings program and keeps its place in the window stack; closing a preview window (cross button or Alt+F4) ends it for good, the same as the Close window button; one Alt+F4 also closes the full-screen *real test* for good (it no longer restarts); **Back to welcome screen** (Activate & test) returns the preview to the welcome screen. Slideshow backgrounds are always shuffled: each time the login screen starts, it begins with a random picture and goes on in random order. Loading animations after login: spinning arc, comet ring, chasing dots, three orbiting dots, bouncing dots, equaliser bars, ripples, pulsing circle, two turning arcs, infinity loop, pulsing grid, chasing squares, turning clock hands, or your own. The size of the loading animation is set in pixels on the Animations page (48 = normal; your own animation is scaled by the same factor).
- Animations tab: clock-screen transition, fade when switching user, fade-out after login (each switchable). After a good password the box fades into a loading animation (spinning arc, chasing dots, pulsing circle and more, in a size you choose, or **your own** `draw(cr, w, h, t)` cairo script, see `examples/`), then waits the delay you choose and fades out over the time you choose
- User list (bottom-left): shown only when the computer has two or more users (can be switched off in settings). A small *User name not listed?* link under it is always there: it asks for the user name by hand, then the password. If only one user was found and someone else logs in that way, the hidden list appears. An account that logs in by hand is remembered and listed from then on; every start the remembered names are checked against the system's accounts, so deleted accounts disappear and accounts LightDM lists by itself are not doubled. (The greeter only remembers them for itself; it cannot change LightDM's own user detection.)
- Password screen: the password is sent by itself when it reaches its learned length (the greeter learns it after a good login; two wrong automatic sends in a row make it forget; Enter always works); after a good password the box disappears and a spinning arc takes its place while the desktop starts; a small hint under the box says *Locked* on a locked screen and *Enter your password* otherwise
- Background blur is soft and only on the password screen; the welcome screen stays sharp
- The login screen waits a moment (about a second) until everything, even weather and news, is loaded and then fades in, so nothing jumps around
- The login-screen pointer (theme and size) is its own setting. When the session starts, a small autostart script (`gdm-ui-greeter-session-cursor`) sets the desktop's root pointer again from YOUR cursor theme and size (XFCE settings, else GNOME settings, else gtk-3.0 settings.ini) and follows later changes; the login-screen sound switch only switches the mixer, it never changes the sound by itself (the sound state at boot comes from the system, see alsactl)
- Falls back to `lightdm-gtk-greeter` if the greeter ever fails to start

## Notes on privacy and permissions

- **If a picture does not show**: the login screen writes the reason to `/var/log/lightdm/seat0-greeter.log` (look for `file not used:`). Every *Apply* and every package install also repairs the owner and permissions of `/usr/share/gdm-ui-greeter` (root-owned, 755 for folders, 644 for files); a caller's umask can no longer leave a folder group-writable, which the login screen refuses.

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

Either open the **Uninstall** page of the settings program and follow its two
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

Both read the version and maintainer from the top of `build-deb.sh`. The two
fonts are kept in `fonts/` (from the
[Google Fonts](https://github.com/google/fonts) repository, SIL OFL 1.1).

## License

The greeter is MIT, see `LICENSE`. The fonts Quicksand and Comfortaa keep
their own license, the SIL Open Font License 1.1 (`fonts/OFL-*.txt`).

- A colour of a welcome item can be "Wallpaper colour 1-3": three readable colours taken from the background picture that is shown at that moment (light on a dark picture, dark on a light one); they follow slideshow changes

- The login screen starts a light compositor (picom, or xcompmgr) so menus follow the installed GTK theme with smooth rounded corners; it is stopped before the desktop session starts. It can be turned off in the settings.
