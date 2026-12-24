"""Validate, store and generate. Pure Python: no GTK, safe to import in the
root helper. Only the person's differences from the defaults are stored, so a
property that was never touched produces nothing and the old code stays in
charge."""
import json
import os
import re
import tempfile
import time

from .elements import ELEMENTS, KINDS, contained, welcome_item

VERSION = 1
MAX_FILE = 256 * 1024
STATES = ("normal", "hover", "active")
ANCHORS = ("top_left", "top", "top_right", "left", "center", "right",
           "bottom_left", "bottom", "bottom_right")
INCIDENTS = ("session_start", "session_end", "click", "hover", "active",
             "login_shown", "auth_success", "auth_failure", "method_change")
# a lead ("pre-triggering") needs an event that can be foreseen
LEAD_OK = ("login_shown",)    # "active" = pressed: not foreseeable
MOVES = ("marked_to_real", "real_to_marked", "marked_to_marked")
NUMBERS = {"font_size": (6, 200), "height": (0, 2000), "width": (0, 4000),
           "border_radius": (0, 999)}
CHANGEABLE = ("opacity", "color", "bg_color", "font_size", "width", "height",
              "padding", "margin", "border_radius")
_COLOR = re.compile(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?")
_FONT = re.compile(r"[\w .\-]{1,80}")


class Invalid(ValueError):
    pass


def num(v, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
        raise Invalid("needs a number from %s to %s, got %r" % (lo, hi, v))
    return v


def color(v):
    if v in ("palette:1", "palette:2", "palette:3"):
        return v
    if isinstance(v, str) and _COLOR.fullmatch(v):
        return v.lower()
    raise Invalid("needs #rrggbb, #rrggbbaa or palette:1-3, got %r" % (v,))


def position(v, essential=False, inside=True):
    lo, hi = (5, 95) if essential else (0, 100)
    if not isinstance(v, dict) or v.get("anchor", "center") not in ANCHORS \
            or v.get("within", "screen") not in ("screen", "parent"):
        raise Invalid("position needs x, y, anchor, within")
    out = {"x": num(v.get("x"), lo, hi), "y": num(v.get("y"), lo, hi),
           "anchor": v.get("anchor", "center"),
           "within": v.get("within", "screen") if inside else "screen"}
    if inside:          # keep = the old slot stays empty; release = others move in
        if v.get("space", "keep") not in ("keep", "release"):
            raise Invalid("space must be keep or release")
        out["space"] = v.get("space", "keep")
    return out


def value(element, key, v):
    """key is 'prop' or, for colours, 'prop.state'."""
    prop, _, state = key.partition(".")
    if prop not in KINDS[element.kind]:
        raise Invalid("%s has no property %s" % (element.id, prop))
    if state and (prop not in ("color", "bg_color") or state not in STATES[1:]
                  or not element.selector):
        raise Invalid("no such state: " + key)
    if prop in ("color", "bg_color"):
        v = color(v)
        if element.essential and len(v) == 9 and int(v[7:], 16) < 64 and prop == "color":
            raise Invalid("too transparent for an element needed to log in")
        return v
    if prop == "font_family":
        if isinstance(v, str) and _FONT.fullmatch(v):
            return v
        raise Invalid("not a font name: %r" % (v,))
    if prop in ("padding", "margin"):     # 1 to 4 values, CSS order
        if not isinstance(v, list) or not 1 <= len(v) <= 4:
            raise Invalid(prop + " needs a list of 1 to 4 numbers")
        return [num(n, 0, 500) for n in v]
    if prop == "position":
        return position(v, element.essential, contained(element))
    if prop in ("width", "height") and v == "auto":
        return v
    lo, hi = NUMBERS[prop]
    if element.essential and prop in ("width", "height"):
        lo = 24
    if element.essential and prop == "font_size":
        hi = 72
    return int(num(v, lo, hi))


def animation(element, a, limits=None):
    """limits (ms, from the caller; 0 or missing = no limit): parent,
    login_shown_lead, success_window."""
    limits = limits or {}
    if not isinstance(a, dict) or a.get("on") not in INCIDENTS:
        raise Invalid("animation needs a known incident in 'on'")
    on = a["on"]
    out = {"on": on, "duration": num(a.get("duration", 250), 1, 60000),
           "delay": num(a.get("delay", 0), 0, 60000),
           "lead": num(a.get("lead", 0), 0, 60000),
           "speed": num(a.get("speed", 1), 0.25, 4)}
    length = out["duration"] / out["speed"]               # real ms of one round
    if limits.get("parent") and length > limits["parent"]:
        raise Invalid("longer than the parent's appearance (%d ms)" % limits["parent"])
    if out["lead"]:
        if on not in LEAD_OK:
            raise Invalid("pre-triggering is not possible for " + on)
        cap = limits.get(on + "_lead", 0)
        if out["lead"] > cap:
            raise Invalid("pre-trigger limit for %s is %d ms" % (on, cap))
        if out["delay"]:
            raise Invalid("use delay or lead, not both")
    if on == "session_end" and out["delay"]:
        raise Invalid("no delay at session end")
    if on == "auth_success" and limits.get("success_window") \
            and out["delay"] + length > limits["success_window"]:
        raise Invalid("would not finish before the session starts")
    times = a.get("times", 1)         # 1 = once, n = times, 0 = loop
    out["times"] = int(num(times, 0, 1000))
    if out["times"] == 0 and on in ("session_end", "auth_success"):
        raise Invalid("a loop cannot run while the greeter is closing")
    changes = a.get("changes", [])
    if not isinstance(changes, list) or len(changes) > 10:
        raise Invalid("at most 10 property changes")
    out["changes"] = []
    seen = set()
    for c in changes:
        p = c.get("prop") if isinstance(c, dict) else None
        if p not in CHANGEABLE or p in seen or (p != "opacity" and p not in KINDS[element.kind]):
            raise Invalid("cannot animate %r here" % (p,))
        seen.add(p)
        if p == "opacity":
            ends = [num(c.get(k), 0, 1) for k in ("from", "to")]
        else:
            ends = [value(element, p, c.get(k)) for k in ("from", "to")]
            if "auto" in ends:
                raise Invalid("'auto' cannot be animated")
        out["changes"].append({"prop": p, "from": ends[0], "to": ends[1]})
    if "move" in a:
        m = a["move"]
        if "position" not in KINDS[element.kind] or not isinstance(m, dict) \
                or m.get("type") not in MOVES:
            raise Invalid("bad movement")
        need = {"marked_to_real": ("from",), "real_to_marked": ("to",),
                "marked_to_marked": ("from", "to")}[m["type"]]
        out["move"] = {"type": m["type"]}
        for k in need:      # a marked point may be off screen (slide in)
            p = m.get(k) or {}
            out["move"][k] = {"x": num(p.get("x"), -100, 200), "y": num(p.get("y"), -100, 200)}
    if not out["changes"] and "move" not in out:
        raise Invalid("the animation changes nothing")
    return out


def appearance(data, eid):
    """ms that the nearest animated parent takes to appear (its 'When:
    login_shown' animations, one round, delay included); 0 = no limit."""
    e = ELEMENTS.get(eid)
    while e is not None and e.parent:
        entry = data.get("elements", {}).get(e.parent, {})
        ms = [a["delay"] + a["duration"] / a.get("speed", 1)
              for a in entry.get("animations", []) if a["on"] == "login_shown"]
        if ms:
            return int(max(ms))
        e = ELEMENTS.get(e.parent)
    return 0


def clean(data, limits=None):
    """(valid data, list of problems). Bad entries are dropped one by one."""
    out, problems = {"version": VERSION, "elements": {}}, []
    if not isinstance(data, dict) or data.get("version") != VERSION \
            or not isinstance(data.get("elements"), dict):
        return out, ["not a style file of version %d" % VERSION]
    for eid, entry in data["elements"].items():
        m = re.fullmatch(r"welcome_([0-9]|1[01]|n[0-9a-f]{8})(_b)?", eid)
        if m:       # made at run time: must survive a load
            welcome_item(m.group(1), "saved", "b" if m.group(2) else "a")
        e = ELEMENTS.get(eid)
        if e is None or not isinstance(entry, dict):
            problems.append("unknown element: %s" % eid)
            continue
        props, anims = {}, []
        raw = entry.get("props", {})
        for k, v in (raw.items() if isinstance(raw, dict) else ()):
            try:
                props[k] = value(e, k, v)
            except Invalid as err:
                problems.append("%s.%s: %s" % (eid, k, err))
        raw = entry.get("animations", [])
        for a in (raw[:20] if isinstance(raw, list) else []):
            try:
                anims.append(animation(e, a, limits))
            except (Invalid, TypeError, AttributeError) as err:
                problems.append("%s animation: %s" % (eid, err))
        if props or anims:
            out["elements"][eid] = {"props": props, "animations": anims}
    return out, problems


def _write(path, data):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
    os.chmod(tmp, 0o644)        # the lightdm user must be able to read it
    os.replace(tmp, path)


def read(path, limits=None):
    try:
        with open(path, "rb") as f:
            raw = f.read(MAX_FILE + 1)
        if len(raw) > MAX_FILE:
            raise ValueError("file too big")
        return clean(json.loads(raw.decode("utf-8")), limits)
    except FileNotFoundError:
        return {"version": VERSION, "elements": {}}, []
    except (OSError, ValueError, RecursionError) as e:
        return {"version": VERSION, "elements": {}}, [str(e)]


class Store:
    """The person's differences, in one JSON file."""

    def __init__(self, path, limits=None):
        self.path, self.limits = path, limits
        self.data, self.problems = read(path, limits)

    def _entry(self, eid):
        return self.data["elements"].setdefault(eid, {"props": {}, "animations": []})

    def set(self, eid, key, v):
        v = value(ELEMENTS[eid], key, v)
        self._entry(eid)["props"][key] = v

    def set_animations(self, eid, anims):
        base = dict(self.limits or {})
        ms = appearance(self.data, eid)
        ok = [animation(ELEMENTS[eid], a, dict(base, parent=ms)
                        if ms and a.get("on") == "login_shown" else base)
              for a in anims]
        self._entry(eid)["animations"] = ok

    def reset(self, eid=None, key=None):
        if eid is None:
            self.data["elements"] = {}
        elif key is None:
            self.data["elements"].pop(eid, None)
        else:
            self._entry(eid)["props"].pop(key, None)

    def save(self):
        _write(self.path, self.data)

    def backup(self, folder):
        os.makedirs(folder, exist_ok=True)
        stem = time.strftime("style-%Y%m%d-%H%M%S")
        p, n = os.path.join(folder, stem + ".json"), 1
        while os.path.exists(p):
            n += 1
            p = os.path.join(folder, "%s-%d.json" % (stem, n))
        _write(p, self.data)
        return p

    def export(self, path, ids=None):
        _write(path, {"version": VERSION, "elements": {
            k: v for k, v in self.data["elements"].items() if ids is None or k in ids}})

    def load(self, path, merge=False):
        """Restore (merge=False) or import (merge=True). Returns problems.
        A file that gives nothing usable never wipes the present settings."""
        if not os.path.isfile(path):
            raise Invalid("no such file: " + path)
        data, problems = read(path, self.limits)
        if problems and not data["elements"]:
            raise Invalid("; ".join(problems))
        if merge:
            for k, v in data["elements"].items():
                old = self._entry(k)
                old["props"].update(v["props"])
                if v["animations"]:
                    old["animations"] = v["animations"]
        else:
            self.data = data
        return problems
