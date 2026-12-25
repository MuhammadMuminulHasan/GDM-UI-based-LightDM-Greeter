# Changelog

## 1.1.1 - 2026-12-25
- The "Login methods" menu no longer has black corners.
- A mouse click no longer leaves the keyboard focus marker on a panel button, or a highlighted menu item.
- Welcome screen: the vertical clock and other items no longer overlap or jump while the greeter starts.
- New settings: background opacity of the user list rows and of the Login methods button (default 0.40, like the panel and password box).
- Update check no longer uses GitHub's rate-limited API; releases now carry a SHA256SUMS file.

## 1.1 - 2026-12-23
- Settings: the tabs of a page wrap onto a second line instead of hiding behind arrows. Maintenance checks for updates when opened and shows the update button only when there is one.
- Accessibility: choose the on-screen keyboard (Onboard, Matchbox, xvkbd or your own command) and the screen reader (Orca or your own command).
- About page: short description, version, GitHub repository and changelog links.
- The Uninstall page is now Maintenance, with a software update from GitHub Releases (checksum checked) and a Reopen Settings button.
- Install commands for Orca, Onboard, fingerprint, security key and Xephyr follow the distribution.
- Packages or recipes for openSUSE, Alpine, Void, Gentoo, Slackware, NixOS and a plain tar.gz.
- PIN, fingerprint, face and security-key login find the right place in the PAM file on Fedora, Arch, openSUSE and others, not only Debian.
- The mouse pointer stays hidden when the login screen starts, until the mouse is moved; on the welcome screen it hides again after 3 seconds of rest.
- Arch Linux PKGBUILD; all package formats install from one file list.
- Fingerprint / face / security key symbol: light plate in the light theme; plate and drawing take the theme colour tint (red stays the "not matched" colour).
- Security key (FIDO2 / U2F) login: set-up in Authentication methods, symbol on the login screen, demo in the preview. Needs libpam-u2f and pamu2fcfg.
- Per-element style engine (gu_style): an optional /etc/lightdm/gdm-ui-greeter-style.json changes colours, sizes, positions and animations of single elements. Absent or empty file = unchanged look; a bad file is ignored. Saved through `gdm-ui-greeter-apply --style`.
- With the fingerprint symbol in the place of the password box, the two now fade while they slide.
- Fingerprint demo in the preview now changes only the fingerprint symbol and its message; the screen is no longer rebuilt.
- Settings program follows the desktop theme (dark / light) and has a Settings window page to force Dark or Light.
- Settings program rearranged: a flat sidebar with seven pages, related pages as tabs inside them, and a search box.
- Void recipe uses the right greeter package names; optional packages for fingerprint and face login are listed.
- Developer mode page: the root PIN is now off by default.
- Size and colour settings for the login-screen texts.
- Keyboard focus: Tab / Shift+Tab and arrow keys across the login page.
- Animations page rearranged in the order things happen.
- Fingerprint login (symbol, anchor or in-box placement, demo in the preview, helper and PAM lines).
- Colour palette now also tints the greeter's own backgrounds: top panel,
  password box, user rows and the hover / pressed highlight of buttons get a
  light tint of the picture's theme colour (dark theme: deep tinted dark,
  light theme: faintly tinted white; grey pictures stay black / white).
  Switch and strength on the Colour palette page; text contrast is checked
  against the tinted panel; a person's own tint colour still wins.
- Login methods menu, login PIN with on-screen keypad, Login methods settings page.
- Loading animations: every style has its own options on the Animations page (speed, number, radius, thickness, length, dot size...), shown for the style that is chosen.
- Each person's own background (Look & feel > Background): the background chooser shows the pictures of a folder as a thumbnail matrix with a preview, and shows what is saved now. New choice before saving: replace the saved pictures or add to them.
- Several monitors: the background is repeated on every monitor except the main one.
- Accessibility: tells that Onboard (on-screen keyboard) and Orca (screen reader) are needed, offers a command to copy or an Install button, greys out the switches and says "... is not installed" while one is missing (settings and login menu).
- New welcome-screen item "Status bar" (date + battery / Wi-Fi icons), split
  from the vertical clock; each part keeps its own position and anchor point.
  Old saved settings are converted automatically.
- Welcome-screen anchor points are chosen with the nine radio buttons (like
  the keypad's) instead of a drop-down list.
- LightDM is now a Pre-Depends and is checked first on every install.
- After a successful login every registered login-page item fades out
  together (duration in settings); the avatar, the name and the loading
  animation stay. A "Welcome" text appears under the loading animation.
- Keypad number font (name, weight, slant) can be chosen in Other appearances.
- PIN security: digits 0-9 only, easy PINs refused, tries counted before the
  check under a lock, locked/disabled accounts refused, no PIN for system accounts (root is allowed),
  `disable` for administrators only, clear "PIN locked" message.

## 1.0 - 2026-12-19
- First release.
- First-run look: forest-mountains background with blur, comet loading
  animation, only the vertical clock (Comfortaa, hours in palette colour 1,
  minutes in colour 2) on the welcome screen, Quicksand Medium everywhere,
  panel and password box opacity 40, avatar size 180. All can be changed.
- Welcome screen items can be placed by an anchor point: centre (default),
  four corners or the middle of an edge.
- `.deb` and `.rpm` packages; LightDM is installed as a dependency.
- Quicksand and Comfortaa fonts (SIL OFL) installed system-wide.
- The uninstall also removes the dependencies that were installed only with
  the greeter (never LightDM or anything else already on the computer).
- Full uninstall: `sudo gdm-ui-greeter-uninstall` or the Uninstall button in
  the settings program (its own Uninstall page, with the steps and a command
  to copy).
