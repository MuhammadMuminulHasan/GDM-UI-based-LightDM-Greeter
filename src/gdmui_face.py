"""Camera detection for face unlock. No GTK, so it can be tested.

list_cameras() -> [{"path", "name", "kind", "why"}]; kind is "ir" or "rgb".
An infra-red camera is recognised by (any of):
  * its pixel formats: only grey formats (GREY, Y8, Y10, Y16 ...) and no colour
    format, read with v4l2-ctl when it is installed;
  * its name: IR, infrared, "Hello" (Windows Hello cameras).
Only capture nodes are listed (a laptop camera makes several /dev/video*
nodes; the metadata ones have index != 0 or no capture role)."""
import os
import re
import shutil
import subprocess

SYSFS = "/sys/class/video4linux"
DEV = "/dev"
GREY = {"GREY", "Y8", "Y10", "Y12", "Y16", "Y8I", "Y12I", "Z16", "BA81"}
NAME_IR = re.compile(r"\b(ir|infra-?red|hello)\b", re.I)


def _read(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return ""


def formats(path):
    """Four-letter pixel formats of the device, or None when v4l2-ctl is
    missing or fails."""
    exe = shutil.which("v4l2-ctl")
    if not exe:
        return None
    try:
        r = subprocess.run([exe, "-d", path, "--list-formats"],
                           capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return set(re.findall(r"'([A-Za-z0-9 ]{4})'", r.stdout))


def classify(name, fmts):
    """-> (kind, why)"""
    if fmts:
        clean = {f.strip() for f in fmts}
        if clean and clean <= GREY:
            return "ir", "only grey pixel formats"
    if NAME_IR.search(name):
        return "ir", "name says infra-red"
    return "rgb", "colour camera"


def list_cameras(sysfs=None, dev=None, fmt_reader=None):
    sysfs = sysfs or SYSFS
    dev = dev or DEV
    fmt_reader = fmt_reader or formats
    out = []
    try:
        nodes = sorted(os.listdir(sysfs),
                       key=lambda n: int(re.sub(r"\D", "", n) or 0))
    except OSError:
        return out
    for n in nodes:
        if not n.startswith("video"):
            continue
        base = os.path.join(sysfs, n)
        if _read(os.path.join(base, "index")) not in ("", "0"):
            continue                      # a second node of the same camera
        path = os.path.join(dev, n)
        name = _read(os.path.join(base, "name")) or n
        fmts = fmt_reader(path)
        if fmts is not None and not fmts:
            continue                      # no pixel format: not a capture node
        kind, why = classify(name, fmts)
        out.append({"path": path, "name": name, "kind": kind, "why": why})
    return out


def summary(cams):
    """(have_ir, have_rgb)"""
    return (any(c["kind"] == "ir" for c in cams),
            any(c["kind"] == "rgb" for c in cams))
