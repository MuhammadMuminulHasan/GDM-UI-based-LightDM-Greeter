"""Turns the stored differences into: GTK3 CSS, a layout table and drawn-widget
options (applied by Python), and animation frames."""
from .elements import ELEMENTS


def _color(v, palette):
    if v.startswith("palette:"):
        i = int(v[-1]) - 1
        if not palette or i >= len(palette):
            return None
        v = palette[i]
    if len(v) == 9:
        r, g, b, a = (int(v[i:i + 2], 16) for i in (1, 3, 5, 7))
        return "rgba(%d,%d,%d,%.3f)" % (r, g, b, a / 255.0)
    return v


def _sel(selector, state, child=""):
    s = {"normal": "", "hover": ":hover", "active": ":active"}[state]
    return ", ".join(part.strip() + s + child for part in selector.split(","))


def generate(data, palette=None):
    """palette: list of up to 3 '#rrggbb' from the colour palette engine."""
    css, layout, drawn, size = [], {}, {}, {}
    # parents first, so a child's rule comes later and wins
    for eid, e in ELEMENTS.items():
        props = data["elements"].get(eid, {}).get("props", {})
        rules = {}              # selector -> declarations
        for key, v in props.items():
            prop, _, state = key.partition(".")
            state = state or "normal"
            if prop == "position":
                layout[eid] = v
                continue
            if not e.selector:
                if prop in ("color", "bg_color"):
                    v = _color(v, palette)
                if v is not None:
                    drawn.setdefault(eid, {})[prop] = v
                continue
            if prop in ("font_size", "font_family", "color"):
                sel = _sel(e.selector, state, e.text)
            else:
                sel = _sel(e.selector, state)
            d = rules.setdefault(sel, [])
            if prop == "font_size":
                d.append("font-size: %dpx;" % v)
            elif prop == "font_family":
                d.append('font-family: "%s";' % v)
            elif prop in ("color", "bg_color"):
                c = _color(v, palette)
                if c:
                    if prop == "color":
                        d.append("color: %s;" % c)
                    else:
                        d.append("background-image: none; background-color: %s;" % c)
            elif prop in ("padding", "margin"):
                d.append("%s: %s;" % (prop, " ".join("%gpx" % n for n in v)))
            elif prop in ("width", "height"):
                # GTK3 CSS knows only minimum sizes
                if v != "auto":
                    d.append("min-%s: %dpx;" % (prop, v))
                    size.setdefault(eid, {})[prop] = v
            elif prop == "border_radius":
                d.append("border-radius: %dpx;" % v)
        css += ["%s { %s }" % (s, " ".join(d)) for s, d in sorted(rules.items()) if d]
    return {"css": "\n".join(css) + ("\n" if css else ""),
            "layout": layout, "size": size, "drawn": drawn}


def _mix(a, b, k):
    if isinstance(a, list):
        four = lambda v: [v[i] for i in {1: (0,) * 4, 2: (0, 1, 0, 1),
                                          3: (0, 1, 2, 1), 4: (0, 1, 2, 3)}[len(v)]]
        return [x + (y - x) * k for x, y in zip(four(a), four(b))]
    if isinstance(a, str):
        a, b = (s if len(s) == 9 else s + "ff" for s in (a, b))
        return "#" + "".join("%02x" % round(int(a[i:i+2], 16) * (1 - k) + int(b[i:i+2], 16) * k)
                             for i in (1, 3, 5, 7))
    return a + (b - a) * k


def frame(anim, t, real=None, palette=None):
    """State of one (validated) animation t ms after its incident (negative
    during a lead). None = not running: show the element as it really is."""
    t = t + anim["lead"] - anim["delay"]
    if t > 0:
        t *= anim.get("speed", 1)
    d, times = anim["duration"], anim["times"]
    if t < 0 or (times and t >= d * times):
        return None
    k = (t % d) / d
    k = k * k * (3 - 2 * k)       # smooth start and end
    out = {}
    for c in anim["changes"]:
        a, b = c["from"], c["to"]
        if c["prop"] in ("color", "bg_color"):
            a, b = (_resolve(x, palette) for x in (a, b))
            if a is None or b is None:
                continue
        out[c["prop"]] = _mix(a, b, k)
    m = anim.get("move")
    if m and (real or m["type"] == "marked_to_marked"):
        a, b = m.get("from", real), m.get("to", real)
        out["x"], out["y"] = _mix(a["x"], b["x"], k), _mix(a["y"], b["y"], k)
    return out


def _resolve(v, palette):
    if v.startswith("palette:"):
        i = int(v[-1]) - 1
        return palette[i] if palette and i < len(palette) else None
    return v
