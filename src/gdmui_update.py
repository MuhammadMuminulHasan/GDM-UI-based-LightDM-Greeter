"""Version, project links and software update from GitHub Releases.
No GTK.  The download and install run as root through
gdm-ui-greeter-update, which takes no file or address from the caller."""
import hashlib
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.request

VERSION = "1.1.1"             # the same as in build-deb.sh
PKG = "gdm-ui-based-lightdm-greeter"
REPO = "https://github.com/MuhammadMuminulHasan/GDM-UI-based-LightDM-Greeter"
CHANGELOG = REPO + "/blob/HEAD/CHANGELOG.md"
LATEST = REPO + "/releases/latest"   # redirects to the newest tag
SUMS = "SHA256SUMS"                  # attached to every release
HELPER = "/usr/lib/gdm-ui-greeter/gdm-ui-greeter-update"
NAME = "GDM-UI-based-LightDM-Greeter"

# install method: does a release file name belong to it?
ASSETS = {
    "deb": lambda n: n == NAME + ".deb",
    "fedora": lambda n: n == NAME + ".rpm",
    "suse": lambda n: n == NAME + "-openSUSE.rpm",
    "arch": lambda n: n == NAME + ".pkg.tar.zst",
    "slackware": lambda n: bool(re.fullmatch(
        re.escape(PKG) + r"-[0-9.]+-noarch-1\.txz", n)),
    "tar": lambda n: n == NAME + ".tar.gz",
}


class UpdateError(Exception):
    pass


class NoRelease(UpdateError):
    pass


def _ok(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def method(root="/", which=shutil.which, ok=_ok):
    """How this copy was installed: a key of ASSETS, or "nixos", "alpine",
    "void", "gentoo" (no release file) or "unknown"."""
    def path(p):
        return os.path.join(root, p)
    if os.path.exists(path("etc/NIXOS")):
        return "nixos"
    if which("dpkg-query") and "install ok installed" in (
            ok("dpkg-query", "-W", "-f", "${Status}", PKG) or ""):
        return "deb"
    if which("pacman") and ok("pacman", "-Qq", PKG) is not None:
        return "arch"
    if which("apk") and ok("apk", "info", "-e", PKG):
        return "alpine"
    if which("xbps-query") and ok("xbps-query", PKG):
        return "void"
    if which("emerge") and os.path.isdir(path("var/db/pkg")) and any(
            os.path.isdir(os.path.join(path("var/db/pkg"), c)) and any(
                re.match(re.escape(PKG) + r"-\d", p)
                for p in os.listdir(os.path.join(path("var/db/pkg"), c)))
            for c in os.listdir(path("var/db/pkg"))):
        return "gentoo"
    log = path("var/lib/pkgtools/packages")
    if os.path.isdir(log) and any(n.startswith(PKG + "-")
                                  for n in os.listdir(log)):
        return "slackware"
    if which("rpm") and ok("rpm", "-q", PKG) is not None:
        if which("dnf"):
            return "fedora"
        return "suse" if which("zypper") else "unknown"
    if os.path.exists(path("usr/bin/gdm-ui-greeter-settings")):
        return "tar"              # installed with setup.sh
    return "unknown"


def number(v):
    m = re.fullmatch(r"v?(\d+(?:\.\d+)*)", v.strip())
    if not m:
        raise UpdateError("Unexpected version name: %s" % v)
    parts = [int(x) for x in m.group(1).split(".")]
    while parts and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def newer(tag, have=VERSION):
    return number(tag) > number(have)


def _open(url):
    req = urllib.request.Request(url, headers={"User-Agent": PKG})
    try:
        return urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise NoRelease("No release is published on GitHub yet.")
        if e.code in (403, 429):
            raise UpdateError("GitHub is limiting requests. Try again later.")
        raise UpdateError("GitHub answered with error %d." % e.code)
    except (urllib.error.URLError, OSError) as e:
        raise UpdateError("Could not reach GitHub: %s"
                          % getattr(e, "reason", e))


def latest(opener=_open):
    """The newest release, without GitHub's API: that allows only a few
    requests an hour from one address, which many people can share."""
    try:
        with opener(LATEST) as r:
            url = r.geturl()
    except OSError as e:
        raise UpdateError("Could not reach GitHub: %s" % e)
    tag = url.partition(REPO + "/releases/tag/")[2]
    if not tag:
        if url.rstrip("/") == REPO + "/releases":
            raise NoRelease("No release is published on GitHub yet.")
        raise UpdateError("GitHub sent an unexpected answer.")
    number(tag)                      # refuses anything but a version
    version = tag.lstrip("v")
    names = [NAME + ext for ext in (".deb", ".rpm", "-openSUSE.rpm",
                                    ".pkg.tar.zst", ".tar.gz")]
    names.append("%s-%s-noarch-1.txz" % (PKG, version))
    base = "%s/releases/download/%s/" % (REPO, tag)
    return {"tag_name": tag,
            "assets": [{"name": n, "browser_download_url": base + n}
                       for n in names]}


def checksum(asset, opener=_open):
    """The SHA-256 of a release file, from the release's SHA256SUMS."""
    url = asset["browser_download_url"].rsplit("/", 1)[0] + "/" + SUMS
    try:
        with opener(url) as r:
            lines = r.read(65536).decode("ascii", "replace").splitlines()
    except OSError as e:
        raise UpdateError("Download failed: %s" % e)
    for line in lines:
        words = line.split()
        if len(words) == 2 and words[1].lstrip("*") == asset["name"]:
            return "sha256:" + words[0].lower()
    raise UpdateError("The release has no checksum, so the file is refused.")


def pick(release, how):
    want = ASSETS.get(how)
    if not want:
        raise UpdateError("There is no one-click update for this kind of "
                          "install. Use the release page: %s/releases" % REPO)
    for a in release["assets"]:
        if want(a.get("name", "")):
            return a
    raise UpdateError("The release has no file for this system.")


def download(asset, folder, opener=_open):
    """Saves the release file; refuses it without a matching SHA-256."""
    url = asset.get("browser_download_url", "")
    if not url.startswith(REPO + "/releases/download/"):
        raise UpdateError("The download address is not this project's.")
    digest = checksum(asset, opener)
    path = os.path.join(folder, os.path.basename(asset["name"]))
    h = hashlib.sha256()
    try:
        with opener(url) as r, open(path, "wb") as f:
            for block in iter(lambda: r.read(65536), b""):
                h.update(block)
                f.write(block)
    except OSError as e:
        raise UpdateError("Download failed: %s" % e)
    if h.hexdigest() != digest[len("sha256:"):]:
        raise UpdateError("Checksum does not match: download refused.")
    os.chmod(path, 0o644)
    return path


def install_command(how, path):
    return {
        "deb": ["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install",
                "-y", "-o", "Dpkg::Options::=--force-confold", path],
        "fedora": ["dnf", "install", "-y", path],
        "suse": ["zypper", "--non-interactive", "install",
                 "--allow-unsigned-rpm", path],
        "arch": ["pacman", "-U", "--noconfirm", path],
        "slackware": ["upgradepkg", path],
    }[how]


def unpack(path, folder):
    """Unpacks the tar.gz; only plain files and folders inside NAME-*/."""
    with tarfile.open(path) as t:
        members = t.getmembers()
        tops = set()
        for m in members:
            parts = m.name.split("/")
            if (m.name.startswith("/") or ".." in parts
                    or not (m.isfile() or m.isdir())):
                raise UpdateError("The archive holds an unsafe entry.")
            tops.add(parts[0])
        if len(tops) != 1 or not next(iter(tops)).startswith(NAME + "-"):
            raise UpdateError("The archive has an unexpected layout.")
        t.extractall(folder, members)
    return os.path.join(folder, tops.pop())


def run(cmd, cwd=None):
    try:
        code = subprocess.run(cmd, cwd=cwd).returncode
    except OSError as e:
        raise UpdateError("Could not run %s: %s" % (cmd[0], e))
    if code:
        raise UpdateError("%s failed (exit code %d)." % (" ".join(cmd[:2]),
                                                         code))


def update():
    """Root only: download the newest release and install it."""
    how = method()
    release = latest()
    if not newer(release["tag_name"]):
        raise UpdateError("Version %s is already the newest." % VERSION)
    asset = pick(release, how)
    # apt reads local files as its own user, so the folder must be readable
    with tempfile.TemporaryDirectory(prefix="gdm-ui-update-") as tmp:
        os.chmod(tmp, 0o755)
        path = download(asset, tmp)
        if how == "tar":
            top = unpack(path, tmp)
            run(["sh", "./install.sh", "/"], cwd=top)
            run(["/usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup", "upgrade"])
        else:
            run(install_command(how, path))
    return release["tag_name"]
