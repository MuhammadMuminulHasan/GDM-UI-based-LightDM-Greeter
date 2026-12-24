"""The rules behind the settings app's pencil window. No GTK."""
from .elements import ELEMENTS, KINDS, contained
from .engine import CHANGEABLE, Invalid, value

# the login screen elements, in the order the settings show them
LOGIN = ("avatar", "user_name", "password_box", "eye_button", "go_button",
         "message", "error_message", "user_row", "other_user", "keypad_key",
         "method_button", "fingerprint", "loading", "welcome_text")
# only what gtk_glue really does for drawn widgets
DRAWN = {"avatar": ("width", "position"), "fingerprint": ("width", "position"),
         "loading": ("width", "color")}
# elements the greeter can move (Box / Overlay children, one widget each)
MOVABLE = ("avatar", "user_name", "password_box", "eye_button", "go_button",
           "message", "other_user", "fingerprint", "method_button")
# (element, property) -> the older setting that is its present default
OLD_KEYS = {("avatar", "width"): "avatar_size",
            ("password_box", "width"): "entry_width",
            ("password_box", "height"): "entry_height",
            ("password_box", "border_radius"): "entry_radius",
            ("user_row", "width"): "user_row_width",
            ("user_row", "height"): "user_row_height",
            ("user_row", "border_radius"): "user_row_radius",
            ("loading", "width"): "anim_size"}
#  older setting -> (lowest, highest, developer default)
OLD_RANGE = {"avatar_size": (80, 400, 180), "entry_width": (160, 700, 230),
             "entry_height": (28, 90, 40), "entry_radius": (0, 45, 22),
             "user_row_width": (0, 800, 0), "user_row_height": (32, 140, 50),
             "user_row_radius": (0, 60, 60), "anim_size": (24, 200, 48)}


def old_number(key, text):
    """Box text for an older setting -> whole pixels, kept inside its range."""
    low, high, _d = OLD_RANGE[key]
    t = str(text).strip().lower()
    if t == "auto" and low == 0 and key == "user_row_width":
        return 0
    if t.endswith("px"):
        t = t[:-2].strip()
    try:
        n = int(round(float(t)))
    except (ValueError, OverflowError):
        raise Invalid("Type a number of pixels (%d to %d)" % (low, high))
    return max(low, min(high, n))


# element -> the existing switch that shows or hides it
SWITCH = {"other_user": "show_switch_user", "loading": "anim_spinner",
          "welcome_text": "welcome_text_show"}


def applicable(eid):
    """Property names that have an effect on this element."""
    e = ELEMENTS[eid]
    if e.kind == "drawn":
        return DRAWN.get(eid, ())
    skip = () if eid in MOVABLE else ("position",)
    if eid == "error_message":      # styled by CSS only, no widget of its own
        skip += ("width", "height")
    return tuple(p for p in KINDS[e.kind] if p not in skip)


def keys(eid):
    """Property keys, with the hover / pressed colour states."""
    out = []
    for p in applicable(eid):
        out.append(p)
        if p in ("color", "bg_color") and ELEMENTS[eid].selector:
            out += [p + ".hover", p + ".active"]
    return out


def has_parent_choice(eid):
    return bool(ELEMENTS[eid].parent) and contained(ELEMENTS[eid])


def animatable(eid):
    e = ELEMENTS[eid]
    if e.kind == "drawn":
        return ("opacity",)
    return ("opacity",) + tuple(p for p in CHANGEABLE
                                if p != "opacity" and p in applicable(eid))


def parse(eid, key, text):
    """Typed text -> a checked value; raises Invalid with a readable reason."""
    prop = key.partition(".")[0]
    text = text.strip()
    try:
        if prop == "opacity":
            v = float(text)
            if not 0 <= v <= 1:
                raise Invalid("opacity is a number from 0 to 1")
            return v
        if prop in ("padding", "margin"):
            v = [int(n) for n in text.replace(",", " ").split()]
        elif prop in ("color", "bg_color", "font_family"):
            v = text
        else:
            v = text if text == "auto" else int(text)
    except ValueError as err:
        if isinstance(err, Invalid):
            raise
        raise Invalid("%s: not a number: %r" % (prop, text))
    return value(ELEMENTS[eid], key, v)


def show_old(v, key=None):
    """An older setting as box text. Only for the user row width does 0 mean
    automatic; a corner radius of 0 is a real value."""
    if v == 0 and key in (None, "user_row_width"):
        return "auto"
    return show(v)


def show(v):
    """A stored value as text."""
    if isinstance(v, list):
        return " ".join(str(n) for n in v)
    if isinstance(v, float) and v.is_integer():   #  spin boxes
        return str(int(v))                        # give 180.0, not 180
    return str(v)


def summary(data, eid):
    entry = data["elements"].get(eid, {})
    out = []
    for k, v in sorted(entry.get("props", {}).items()):
        out.append(k.replace("_", " ") + ("" if k == "position" else " " + show(v)))
    n = len(entry.get("animations", []))
    if n:
        out.append("%d animation(s)" % n)
    return ", ".join(out)


#  the two texts of each welcome item: (name of a, name of b)
WELCOME_TEXTS = {"vclock": ("Hours", "Minutes"), "statusbar": ("Date",),
                 "clock": ("Time", "Date"), "weekday": ("Day name", "Date"),
                 "text": ("Text",),
                 "weather": ("Temperature", "Condition and city"),
                 "news": ("Headline", "News source"),
                 "countdown": ("Days left", "Event name"),
                 "calendar": ("Month name", "Days"),
                 "dayline": ("Line",), "sun": ("Sunrise and sunset",)}


def welcome_rows(item):
    """Pencil rows of one welcome item: (own, shared). own is a list
    of (part, name): elements welcome_<id>[_b]. shared is a list of (element
    id, name): catalog elements that the item shows, one look for all."""
    kind = item["type"]
    names = WELCOME_TEXTS[kind]
    own = [("a", names[0])]
    if len(names) > 1:
        own.append(("b", names[1]))
    off = {"clock": "show_date", "weekday": "show_date", "news": "source"}
    if kind in off and not item.get(off[kind]):
        own = own[:1]
    shared = []
    if kind == "statusbar":
        if not item.get("show_date"):
            own = []
        else:
            shared.append(("date", "All dates"))
        if item.get("show_status"):
            shared.append(("status_icons", "Status icons"))
    elif kind == "clock" and item.get("show_date"):
        shared.append(("date", "All dates"))
    elif kind == "weather":
        shared += [("weather_text", "Condition and city (shared look)"),
                   ("weather_icon", "Weather symbol")]
    return own, shared


#  Which settings of a welcome item are where. Content and on/off
# switches stay on the page; size and colour sit beside the pencil row; the
# rest is in the pencil window. (widget type, item key, label, extra...)
def welcome_outside(kind):
    return {"clock": [("toggle", "show_date", "Show the date under the time")],
            "weekday": [("toggle", "show_date", "Show the date under the day")],
            "statusbar": [("toggle", "show_date", "Show the date"),
                          ("toggle", "show_status",
                           "Show battery and internet icons (view only)")],
            "text": [("text", "text", "Text (Enter = new line)")],
            "weather": [("entry", "city", "City (e.g. Dhaka)")],
            "news": [("entry", "url", "Feed web address (RSS or Atom)"),
                     ("toggle", "source", "Show the name of the news source")],
            "countdown": [("entry", "label", "Event name"),
                          ("entry", "date", "Date (YYYY-MM-DD)")],
            "calendar": [("choice", "week_start", "Week starts on",
                          (("mon", "Monday"), ("sun", "Sunday")))],
            "dayline": [("text", "quotes", "Your lines (one per line)")],
            "sun": [("entry", "lat", "Latitude (north +, e.g. 51.5)"),
                    ("entry", "lon", "Longitude (east +, e.g. -0.13)")],
            }.get(kind, [])


def welcome_quick(item, part):
    """(size key or None, colour key or None) beside the pencil row. part is
    "a", "b" or "status_icons"."""
    kind = item["type"]
    if part == "status_icons":
        return "status_size", None if item.get("show_date") else "color"
    if kind == "statusbar":
        return "date_size", "color"
    if part == "a":
        return "size", "color"
    return ("date_size" if kind in ("clock", "weekday", "countdown",
                                    "calendar") else None,
            "color2" if kind == "vclock" else None)


def _position(x="x", y="y", anchor="anchor"):
    return [("spin", x, "Position X (%)", 0, 100, 0.5, 1),
            ("spin", y, "Position Y (%)", 0, 100, 0.5, 1),
            ("anchor", anchor, "Anchor point")]


def welcome_in_pencil(item, part):
    """(settings of this text, position of the item or of this part)."""
    kind = item["type"]
    if part == "status_icons":
        return [], _position("sx", "sy", "sanchor")
    font = [("font", "font", "Font (whole item)")]
    if kind == "statusbar":
        return ([("entry", "date_format", "Date format")] + font,
                _position("dx", "dy", "danchor"))
    if part == "b":
        out = {"clock": [("entry", "date_format", "Date format")],
               "weekday": [("entry", "date_format", "Date format")],
               "vclock": [("entry", "minute_format", "Minutes format")],
               }.get(kind, [])
        return out, _position()
    out = {"clock": [("entry", "time_format", "Time format")],
           "weekday": [("entry", "format", "Day format (%A full, %a short)"),
                       ("check", "uppercase", "Capital letters")],
           "vclock": [("entry", "hour_format", "Hours format"),
                      ("spin", "line_gap", "Line gap (px, can be negative)",
                       -300, 300, 1, 0)],
           "weather": [("choice", "units", "Temperature",
                        (("c", "Celsius (\u00b0C)"),
                         ("f", "Fahrenheit (\u00b0F)")))],
           "news": [("spin", "refresh", "New headlines every (minutes)",
                     5, 240, 5, 0),
                    ("spin", "rotate", "Next headline every (seconds)",
                     4, 120, 1, 0),
                    ("spin", "width", "Width (% of the screen)", 10, 95, 1, 0),
                    ("spin", "lines", "Lines of a headline", 1, 8, 1, 0)],
           "sun": [("entry", "time_format", "Time format")],
           }.get(kind, [])
    return out + font, _position()


def welcome_hidden(item, part):
    """Look properties of the pencil that the item's own settings already give
    (one place of truth)."""
    size, colour = welcome_quick(item, part)
    out = set()
    if size:
        out.add("font_size")
    if colour:
        out.add("color")
    if part == "a":
        out.add("font_family")
    return out


def quick_set(store, eid, key, text):
    """A control beside a row: an empty text goes back to the default."""
    if str(text).strip():
        store.set(eid, key, parse(eid, key, str(text)))
    elif eid in store.data["elements"]:
        store.reset(eid, key)
