"""Shared by the greeter, the settings program and the settings writer:
the Welcome-screen items (what they are, how they are checked, how old
settings are turned into items)."""
import colorsys
import json
import math
import os
import re
import stat
import xml.etree.ElementTree as ET

ITEM_TYPES = ("clock", "vclock", "text", "weather", "weekday", "news")
MAX_ITEMS = 12
ONLY_ONE = ("clock", "vclock", "weather", "weekday", "news")   # text boxes: many

# per type: its own settings with their defaults (type of default = type of value)
ITEM_DEFAULTS = {
    "clock": {"time_format": "%H:%M", "date_format": "%A, %d %B",
              "show_date": True, "size": 110, "date_size": 22},
    # vertical clock: hours over minutes, a date and view-only battery /
    # Wi-Fi icons; each of the three parts has its own position
    "vclock": {"hour_format": "%H", "minute_format": "%M",
               "date_format": "%A, %B %d", "show_date": True,
               "show_status": True, "size": 85, "date_size": 14,
               "status_size": 14, "color2": "auto2",
               "line_gap": -10, "dx": 2.5, "dy": 5.0, "sx": 97.5, "sy": 5.0},
    "text": {"text": "Welcome", "size": 28},
    "weather": {"city": "", "units": "c", "size": 34},
    "weekday": {"format": "%A", "uppercase": True, "show_date": True,
                "date_format": "%d %B %Y", "size": 64, "date_size": 20},
    "news": {"url": "", "refresh": 30, "rotate": 12, "source": True,
             "size": 26, "width": 36, "lines": 3},
}
RANGES = {"size": (8, 400), "date_size": (8, 200), "status_size": (10, 64), "line_gap": (-300, 300), "refresh": (5, 240),
          "rotate": (4, 120), "width": (10, 95), "lines": (1, 8)}
START_POS = {"clock": (50, 34), "text": (50, 62), "weather": (50, 89),
             "weekday": (50, 18), "news": (50, 76), "vclock": (50, 46)}
# Anchor point: which point of an item sits at its X / Y position.
# name -> (horizontal 0..1, vertical 0..1); 0 = left / top, 1 = right / bottom
ANCHORS = {
    "top_left": (0.0, 0.0), "top": (0.5, 0.0), "top_right": (1.0, 0.0),
    "left": (0.0, 0.5), "center": (0.5, 0.5), "right": (1.0, 0.5),
    "bottom_left": (0.0, 1.0), "bottom": (0.5, 1.0),
    "bottom_right": (1.0, 1.0),
}
DEFAULT_ANCHOR = "center"


def anchor_of(v, default=DEFAULT_ANCHOR):
    """A valid anchor name (anything unknown becomes the default)."""
    return v if isinstance(v, str) and v in ANCHORS else default


_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def valid_color(s):
    return bool(isinstance(s, str) and _COLOR.match(s))


# A colour of a welcome item may also be "auto1" .. "auto3": one of three
# readable colours taken from the background picture that is shown now.
AUTO = ("auto1", "auto2", "auto3")


def valid_item_color(s):
    return valid_color(s) or s in AUTO


def _lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = rgb
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(l1, l2):
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


AUTO_DIM_MAX = 0.55          # the most the picture is darkened automatically
FALLBACK_PALETTE = ("#ffffff", "#e3e9f5", "#c9d3e8")

# Settings of the automatic colour palette (page "Colour palette").
PAL_DEFAULTS = {
    "pal_enabled": True,        # text colours follow the background picture
    "pal_panel": True,          # top panel text
    "pal_primary": True,        # primary ("bright") text
    "pal_dim": True,            # dim text, made from the primary colour
    "pal_entry": True,          # password box text and icons
    "pal_items": True,          # welcome items left on "Default"
    "pal_min_contrast": 7.0,    # colour 1 aims for at least this
    "pal_tint": 0.35,           # how much colour 1 leans to the theme colour
    "pal_vivid": 0.5,           # theme colour: 0 = biggest area, 1 = most vivid
    "pal_dim_amount": 0.30,     # how far dim text moves toward the background
    "pal_dim_min_contrast": 4.5,
    "pal_auto_dim": True,       # darken the picture a little if text needs it
    "pal_fade_ms": 1000,        # change of colours when the picture changes
    "pal_color1": "", "pal_color2": "", "pal_color3": "",
}


# ---- OKLab: lightness and hue that behave like the eye (for the palette) ----
def _srgb_to_lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _lin_to_srgb(c):
    c = max(0.0, min(1.0, c))
    return 255.0 * (c * 12.92 if c <= 0.0031308
                    else 1.055 * c ** (1 / 2.4) - 0.055)


def to_oklab(rgb):
    r, g, b = (_srgb_to_lin(v) for v in rgb)
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3.0)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3.0)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3.0)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _oklab_lin(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def from_oklch(L, C, h):
    """sRGB (0-255) for lightness L, chroma C, hue h; chroma is reduced
    until the colour fits into sRGB."""
    L = max(0.0, min(1.0, L))
    for _ in range(40):
        lin = _oklab_lin(L, C * math.cos(h), C * math.sin(h))
        if all(-0.0005 <= v <= 1.0005 for v in lin):
            break
        C *= 0.92
    return tuple(_lin_to_srgb(v) for v in lin)


def to_oklch(rgb):
    L, a, b = to_oklab(rgb)
    return L, math.hypot(a, b), math.atan2(b, a)


def to_hex(rgb):
    return "#%02x%02x%02x" % tuple(int(round(max(0, min(255, v))))
                                   for v in rgb)


def _hex_rgb(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


def _pct(sorted_values, p):
    return sorted_values[int(p * (len(sorted_values) - 1))]


def _theme_colour(pixels, vivid):
    """The most characteristic colour of the picture, as (L, C, h): hue
    groups are scored by their size and their vividness (vivid: 0 = size
    only, 1 = vividness only). Grey pictures give their average colour."""
    bins = [[0.0, 0.0, 0.0, 0.0] for _ in range(24)]       # n, L, a, b
    total = 0
    for p in pixels:
        L, C, h = to_oklch(p)
        total += 1
        if C < 0.035 or L < 0.12 or L > 0.96:
            continue
        k = int(((h % (2 * math.pi)) / (2 * math.pi)) * 24) % 24
        e = bins[k]
        e[0] += 1
        e[1] += L
        e[2] += C * math.cos(h)
        e[3] += C * math.sin(h)
    best, best_score = None, 0.0
    for k in range(24):
        # a hue group also counts its two neighbours, so one colour split
        # over a bin edge is not lost
        n = bins[k][0] + 0.5 * (bins[k - 1][0] + bins[(k + 1) % 24][0])
        if bins[k][0] < max(2, total * 0.01):
            continue
        e = bins[k]
        chroma = math.hypot(e[2], e[3]) / e[0]
        score = (n / total) ** (1.0 - vivid) * (chroma / 0.2) ** vivid
        if score > best_score:
            best, best_score = e, score
    if best is None:                       # grey picture
        mean = tuple(sum(p[i] for p in pixels) / len(pixels)
                     for i in range(3))
        return to_oklch(mean)
    L, a, b = best[1] / best[0], best[2] / best[0], best[3] / best[0]
    return L, math.hypot(a, b), math.atan2(b, a)


def make_palette(pixels, light_text, overlay=(0, 0, 0), dim=0.0, opts=None,
                 panel=None):
    """The automatic palette of a background picture.

    pixels      sample of (r, g, b) 0-255, row by row (the first two rows of
                the 32x32 sample are the top strip, where the panel is)
    light_text  True: light text (dark theme), False: dark text
    overlay,dim the layer the greeter paints over the picture
    panel       (surface colour, opacity) of the top panel, or None
    Returns a dict: c1 (best readable), c2 (the picture's theme colour, made
    readable), c3 (a tint of c2), dim (dim text, made from c1), plus the
    contrast numbers. Never raises for odd input."""
    o = dict(PAL_DEFAULTS)
    o.update(opts or {})
    if not pixels:
        pixels = [(128, 128, 128)]
    mc = _num(o["pal_min_contrast"], 3.0, 15.0, 7.0)
    tint = _num(o["pal_tint"], 0.0, 1.0, 0.35)
    vivid = _num(o["pal_vivid"], 0.0, 1.0, 0.5)
    dimamt = _num(o["pal_dim_amount"], 0.0, 1.0, 0.30)
    dmc = _num(o["pal_dim_min_contrast"], 3.0, 8.0, 4.5)
    dim = max(0.0, min(1.0, dim))
    ext = 1.0 if light_text else 0.0                 # lightness of the text side

    def refs(d):
        """What the text really sits on, for the layer strength d: the
        picture under the layer; under the top panel also the panel's own
        surface. Returns the shown pixels and the reference luminance of
        the hardest places (bright ones for light text)."""
        sh = [tuple(p[i] * (1 - d) + overlay[i] * d for i in range(3))
              for p in pixels]
        ls = sorted(luminance(p) for p in sh)
        r = _pct(ls, 0.85) if light_text else _pct(ls, 0.15)
        if panel and len(pixels) >= 64:
            surf, op = panel
            strip = sorted(luminance(tuple(q[i] * (1 - op) + surf[i] * op
                                           for i in range(3)))
                           for q in sh[:64])
            sr = _pct(strip, 0.85) if light_text else _pct(strip, 0.15)
            r = max(r, sr) if light_text else min(r, sr)
        return sh, r
    shown, ref = refs(dim)
    dim_used = dim
    if o.get("pal_auto_dim"):          # darken (or lighten) only as needed
        end = luminance((ext * 255,) * 3)
        d = dim
        while contrast(end, ref) < mc and d < AUTO_DIM_MAX:
            d = min(AUTO_DIM_MAX, d + 0.025)
            shown, ref = refs(d)
            dim_used = d
    bgmean = tuple(sum(p[i] for p in shown) / len(shown) for i in range(3))
    def readable(L, C, h, target):
        """Move L toward the text side until the contrast is enough."""
        steps = [L + (ext - L) * i / 60.0 for i in range(61)]
        for s in steps:
            rgb = from_oklch(s, C, h)
            if contrast(luminance(rgb), ref) >= target:
                return rgb
        return from_oklch(ext, C, h)

    theme_L, theme_C, theme_h = _theme_colour(pixels, vivid)
    # colour 2: the theme colour, only lightened/darkened as far as needed
    t2 = max(4.5, mc - 2.0)
    c2 = readable(theme_L, theme_C, theme_h, t2)
    # colour 3: a tint of colour 2 (further to the text side, softer)
    L2, C2, h2 = to_oklch(c2)
    c3 = from_oklch(L2 + (ext - L2) * 0.40, C2 * 0.55, h2)
    # colour 1: as readable as possible, leaning a little to the theme hue
    start = 0.97 if light_text else 0.10
    c1 = readable(start, min(theme_C, 0.07) * tint, theme_h, mc)
    best = from_oklch(ext, 0.0, 0.0)
    if contrast(luminance(c1), ref) < mc and \
            contrast(luminance(best), ref) > contrast(luminance(c1), ref):
        c1 = best                      # the tint costs readability: drop it
    out = [to_hex(c1), to_hex(c2), to_hex(c3)]
    for k, key in enumerate(("pal_color1", "pal_color2", "pal_color3")):
        if valid_color(o.get(key)):
            out[k] = o[key]
    # dim text: made from colour 1, a little closer to the background
    base = _hex_rgb(out[0])
    b_lab, bg_lab = to_oklab(base), to_oklab(bgmean)
    dimc = base
    for amt in [dimamt * (1 - i / 10.0) for i in range(11)]:
        lab = tuple(b_lab[i] * (1 - amt) + bg_lab[i] * amt for i in range(3))
        L, a, b = lab
        rgb = from_oklch(L, math.hypot(a, b), math.atan2(b, a))
        dimc = rgb
        if contrast(luminance(rgb), ref) >= dmc:
            break
    return {"c1": out[0], "c2": out[1], "c3": out[2], "dim": to_hex(dimc),
            "contrast1": contrast(luminance(_hex_rgb(out[0])), ref),
            "contrast2": contrast(luminance(_hex_rgb(out[1])), ref),
            "contrast_dim": contrast(luminance(dimc), ref),
            "wanted": mc, "dim_used": dim_used}


def palette(pixels, overlay=(0, 0, 0), dim=0.0):
    """Old interface: the three colours as a list (light text on a dark
    layer, dark text on a light layer)."""
    p = make_palette(pixels, sum(overlay) < 384, overlay, dim)
    return [p["c1"], p["c2"], p["c3"]]


def _num(v, lo, hi, default):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, v))


def _text(v, limit, keep_newlines=False):
    s = str(v if v is not None else "")
    out = []
    for ch in s:
        if ch == "\n" and keep_newlines:
            out.append(ch)
        elif ch.isprintable():
            out.append(ch)
    return "".join(out)[:limit]


def new_item(kind):
    """A fresh item of this type with default settings and position."""
    x, y = START_POS[kind]
    it = {"type": kind, "x": x, "y": y, "anchor": DEFAULT_ANCHOR,
          "font": "", "color": ""}
    it.update(ITEM_DEFAULTS[kind])
    if kind == "vclock":              # date: left edge, icons: right edge
        it["danchor"], it["sanchor"] = "left", "right"
    if kind == "vclock":              # hours: palette colour 1, the rest:
        it["font"] = "Comfortaa"      # palette colour 2, font Comfortaa
        it["color"] = "auto1"
    return it


def clean_item(d):
    """A checked copy of one item, or None if it is not usable."""
    if not isinstance(d, dict) or d.get("type") not in ITEM_TYPES:
        return None
    kind = d["type"]
    sx, sy = START_POS[kind]
    out = {"type": kind,
           "x": round(_num(d.get("x"), 0, 100, sx), 1),
           "y": round(_num(d.get("y"), 0, 100, sy), 1),
           "anchor": anchor_of(d.get("anchor")),
           "font": _text(d.get("font"), 80),
           "color": d.get("color") if valid_item_color(d.get("color")) else ""}
    for key, dv in ITEM_DEFAULTS[kind].items():
        v = d.get(key, dv)
        if isinstance(dv, bool):
            out[key] = bool(v)
        elif isinstance(dv, float):      # a position in percent
            out[key] = round(_num(v, 0, 100, dv), 1)
        elif key == "color2":
            out[key] = v if valid_item_color(v) else ""
        elif isinstance(dv, int):
            lo, hi = RANGES.get(key, (8, 200))
            out[key] = int(round(_num(v, lo, hi, dv)))
        elif key == "url":      # a web address of a news feed, or nothing
            u = _text(v, 300).strip()
            out[key] = u if u.lower().startswith(("http://", "https://")) \
                and " " not in u else ""
        elif key == "units":
            out[key] = v if v in ("c", "f") else "c"
        elif key == "text":
            out[key] = _text(v, 400, keep_newlines=True)
        else:
            out[key] = _text(v, 120)
    if kind == "vclock":     # the date and the icons have their own anchors
        out["danchor"] = anchor_of(d.get("danchor"), "left")
        out["sanchor"] = anchor_of(d.get("sanchor"), "right")
    return out


def parse_items(raw):
    """List of checked items from the stored text, or None when the text is
    missing or broken (then the old settings are used instead)."""
    if raw is None or not str(raw).strip():
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, list):
        return None
    items, seen = [], set()
    for d in data[:MAX_ITEMS]:
        it = clean_item(d)
        if it is None:
            continue
        if it["type"] in ONLY_ONE:
            if it["type"] in seen:
                continue
            seen.add(it["type"])
        items.append(it)
    return items


def dump_items(items):
    """One ASCII-only line, safe inside the config file."""
    return json.dumps(items, ensure_ascii=True, separators=(",", ":"))


def legacy_items(get):
    """The welcome screen of a new install (nothing saved yet): only the
    vertical clock. (Old 'clock screen' settings are no longer carried over;
    get(key, default) is kept so callers need no change.)"""
    return [clean_item(new_item("vclock"))]


def _old_legacy_items(get):
    """Items equal to the old 'clock screen' settings. get(key, default)."""
    clock = new_item("clock")
    clock.update({
        "time_format": str(get("lock_time_format", "%H:%M")),
        "date_format": str(get("lock_date_format", "%A, %d %B")),
        "size": int(get("clock_font_size", 110)),
        "date_size": int(get("date_font_size", 22)),
        "font": str(get("clock_font", ""))})
    items = [clean_item(clock)]
    if get("weather_enabled", False) and str(get("weather_city", "")).strip():
        w = new_item("weather")
        w["city"] = str(get("weather_city", ""))
        w["units"] = str(get("weather_units", "c"))
        pos = str(get("weather_position", "right"))
        w["x"] = {"left": 25, "center": 50, "right": 75}.get(pos, 75)
        items.append(clean_item(w))
    return [i for i in items if i]


# ---------------------------------------------------------------------------
# Top panel items: what is in the panel, in which order, left / centre / right
# ---------------------------------------------------------------------------
PANEL_TYPES = ("hostname", "clock", "layout", "session", "battery", "wifi",
               "sound", "a11y", "power", "text")
PANEL_ONLY_ONE = tuple(t for t in PANEL_TYPES if t != "text")
MAX_PANEL = 16
ALIGNS = ("left", "center", "right")
PANEL_DEFAULTS = {
    "clock": {"format": "%a %d %b  %H:%M", "font": "", "color": ""},
    "text": {"text": "Text", "font": "", "color": ""},
}
CLOCK_PRESETS = (
    ("%a %d %b  %H:%M", "Day, date, time (Sun 13 Dec  19:05)"),
    ("%H:%M  %a %d %b", "Time, then day and date (19:05  Sun 13 Dec)"),
    ("%H:%M", "Time only, 24-hour (19:05)"),
    ("%I:%M %p", "Time only, 12-hour (07:05 PM)"),
    ("%a %I:%M %p", "Day and 12-hour time (Sun 07:05 PM)"),
    ("%A, %d %B  %H:%M", "Full day and month name, time"),
    ("%d/%m/%Y  %H:%M", "Numeric date, time (13/12/2026  19:05)"),
)


def new_panel_item(kind):
    it = {"type": kind, "align": "left" if kind == "hostname" else
          "center" if kind == "clock" else "right"}     # clock: in the middle
    it.update(PANEL_DEFAULTS.get(kind, {}))
    return it


def clean_panel_item(d):
    if not isinstance(d, dict) or d.get("type") not in PANEL_TYPES:
        return None
    kind = d["type"]
    out = {"type": kind,
           "align": d.get("align") if d.get("align") in ALIGNS else
           new_panel_item(kind)["align"]}
    for key, dv in PANEL_DEFAULTS.get(kind, {}).items():
        v = d.get(key, dv)
        if key == "color":
            out[key] = v if valid_color(v) else ""
        elif key == "text":
            out[key] = _text(v, 120)
        elif key == "format":
            out[key] = _text(v, 120) or dv
        else:
            out[key] = _text(v, 80)
    return out


def parse_panel(raw):
    """Checked panel items from the stored text, or None when missing or
    broken. Each kind appears once (text boxes: many); only the first item
    asking for the centre gets it, later ones move to the right."""
    if raw is None or not str(raw).strip():
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, list):
        return None
    items, seen, centre = [], set(), False
    for d in data[:MAX_PANEL]:
        it = clean_panel_item(d)
        if it is None:
            continue
        if it["type"] in PANEL_ONLY_ONE:
            if it["type"] in seen:
                continue
            seen.add(it["type"])
        if it["align"] == "center":
            if centre:
                it["align"] = "right"
            centre = True
        items.append(it)
    return items


def dump_panel(items):
    return json.dumps(items, ensure_ascii=True, separators=(",", ":"))


def legacy_panel(get):
    """The panel the old yes/no settings described. get(key, default)."""
    items = []
    if get("show_hostname", True):
        items.append(new_panel_item("hostname"))
    # right side: the old order, nearest the right edge first
    order = [("show_power", "power", True), ("show_a11y_menu", "a11y", True),
             ("show_session", "session", True),
             ("show_layout", "layout", True), ("show_clock", "clock", True),
             ("show_sound_toggle", "sound", False),
             ("show_wifi_toggle", "wifi", False),
             ("show_battery", "battery", False)]
    for key, kind, default in order:
        if get(key, default):
            it = new_panel_item(kind)
            if kind == "clock":
                it["format"] = str(get("clock_format", it["format"])) or \
                    it["format"]
            items.append(it)
    return [i for i in (clean_panel_item(x) for x in items) if i]


# ---------------------------------------------------------------------------
# Which files the login screen may open
# ---------------------------------------------------------------------------
def trust_problem(p):
    """None when the login screen may open this file; else why not. Only a
    plain file that belongs to root and that nobody else may change, inside
    folders that root controls too."""
    try:
        rp = os.path.realpath(p)
        st = os.stat(rp)
        if not stat.S_ISREG(st.st_mode):
            return "%s is not a plain file" % rp
        if st.st_uid != 0:
            return "%s does not belong to root" % rp
        if st.st_mode & 0o022:
            return "%s can be changed by others (mode %o)" % (
                rp, st.st_mode & 0o7777)
        if not st.st_mode & 0o004:
            return "%s cannot be read by the login screen (mode %o)" % (
                rp, st.st_mode & 0o7777)
        d = os.path.dirname(rp)
        while True:
            ds = os.stat(d)
            if ds.st_uid != 0:
                return "folder %s does not belong to root" % d
            if ds.st_mode & 0o022:
                return "folder %s can be changed by others (mode %o)" % (
                    d, ds.st_mode & 0o7777)
            if not ds.st_mode & 0o001:
                return "folder %s cannot be entered by the login screen " \
                       "(mode %o)" % (d, ds.st_mode & 0o7777)
            if d == "/":
                return None
            d = os.path.dirname(d)
    except (OSError, TypeError, ValueError) as e:
        return "%s: %s" % (p, e)


# ---------------- keyboard layouts of a person ----------------
LAYOUTS_FILE = "/var/lib/gdm-ui-greeter/layouts.json"


def _pairs(layouts, variants):
    """"us,bd" + ",phonetic" -> [("us", ""), ("bd", "phonetic")]"""
    lay = [x.strip() for x in (layouts or "").split(",") if x.strip()]
    var = [x.strip() for x in (variants or "").split(",")]
    return [(l, var[i] if i < len(var) else "") for i, l in enumerate(lay)]


def read_system_layouts(path="/etc/default/keyboard"):
    """The layouts set for the whole computer."""
    try:
        with open(path) as f:
            text = f.read(65536)
    except OSError:
        return []
    vals = dict(re.findall(r'^\s*(XKBLAYOUT|XKBVARIANT)\s*=\s*"?([^"\n]*)"?',
                           text, re.M))
    return _pairs(vals.get("XKBLAYOUT"), vals.get("XKBVARIANT"))


def parse_xfce_layouts(data):
    """The layouts in an XFCE keyboard-layout.xml, or None when the person
    uses the computer's setting."""
    if not data or b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        return None                   # nothing that could expand or fetch
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return None
    vals = {}
    for default in root.iter("property"):
        if default.get("name") == "Default":
            for p in default.findall("property"):
                vals[p.get("name")] = p.get("value", "")
    if vals.get("XkbDisable", "false").lower() == "true":
        return None
    out = _pairs(vals.get("XkbLayout"), vals.get("XkbVariant"))
    return out or None


XFCE_LAYOUT_FILE = ".config/xfce4/xfconf/xfce-perchannel-xml/keyboard-layout.xml"


def layout_choice(available, pairs):
    """available: [(object, name, short, description)] as LightDM lists them.
    Returns the entries that match pairs, in the order of pairs. Empty when
    nothing matches (the caller then shows everything)."""
    by = {}
    for entry in available:
        by[re.sub(r"[^a-z0-9]", "", entry[1].lower())] = entry
    out = []
    for lay, var in pairs:
        key = re.sub(r"[^a-z0-9]", "", (lay + var).lower())
        e = by.get(key)
        if e is None and var:
            e = by.get(re.sub(r"[^a-z0-9]", "", lay.lower()))
        if e is not None and e not in out:
            out.append(e)
    return out


def load_layout_table():
    """{"system": [[layout, variant]...], "users": {name: [...]}} as written
    by 'Apply'; without it the computer's own setting is used."""
    try:
        with open(LAYOUTS_FILE) as f:
            d = json.load(f)
        if isinstance(d, dict):
            d.setdefault("users", {})
            d.setdefault("system", [])
            return d
    except (OSError, ValueError):
        pass
    return {"system": [list(p) for p in read_system_layouts()], "users": {}}
