# Changelog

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
