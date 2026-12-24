"""Element catalog. Selectors come from the 1.1 sources. An element that is not
here gets its controls by register(); nothing else has to be written for CSS."""
from dataclasses import dataclass, replace

BOX = ("padding", "margin", "height", "width", "border_radius", "bg_color", "position")
TEXT = ("font_size", "font_family", "color")
KINDS = {
    "text": TEXT + BOX,
    "container": BOX,
    "button": TEXT + BOX,
    "input": TEXT + BOX,
    "image": ("height", "width", "margin", "border_radius", "bg_color", "position"),
    "drawn": ("height", "width", "margin", "color", "bg_color", "position"),
}


@dataclass(frozen=True)
class Element:
    id: str
    label: str
    kind: str
    selector: str = ""          # CSS node; "" = drawn or positioned by Python only
    text: str = ""              # child node that carries the text, e.g. " label"
    parent: str = ""
    important: tuple = ()       # shown outside the pencil window
    essential: bool = False     # login breaks if this is lost: tighter limits


ELEMENTS = {}

#  their own parent: there is no slot to keep or give up
ROOTS = ("background", "panel", "welcome_text", "loading", "menu_item", "tooltip")


def contained(e):
    """True if the element sits in a container's layout. Element.parent is only
    for inheritance, so an empty parent does not mean "not contained"."""
    return e.id not in ROOTS and not e.id.startswith("welcome_")


def register(e):
    if e.kind not in KINDS:
        raise ValueError("unknown kind: " + e.kind)
    if e.id in ELEMENTS or (e.parent and e.parent not in ELEMENTS):
        raise ValueError("duplicate id or unknown parent: " + e.id)
    ELEMENTS[e.id] = e
    return e


FS, C, BG = "font_size", "color", "bg_color"
for _e in (
    Element("background", "Background", "drawn"),
    Element("panel", "Top panel", "container", ".gu-panel", important=("height", BG)),
    Element("panel_text", "Panel text", "text", ".gu-panel label", parent="panel", important=(FS, C)),
    Element("panel_button", "Panel buttons", "button", ".gu-panel button", " label", "panel"),
    Element("panel_clock", "Panel clock", "text", ".gu-panel label.gu-pclock", parent="panel"),
    Element("avatar", "Login picture", "drawn", important=("width",)),
    Element("user_name", "User name", "text", ".gu-name", important=(FS, C)),
    Element("password_box", "Password box", "input", ".gu-entry",
            important=("width", "height", BG), essential=True),
    Element("eye_button", "Show password button", "button", ".gu-eye", parent="password_box"),
    Element("go_button", "Login button", "button", ".gu-go", parent="password_box", essential=True),
    Element("message", "Hint / error message", "text", ".gu-msg", important=(C,)),
    Element("error_message", "Error message", "text", ".gu-msg.gu-error", parent="message"),
    Element("welcome_text", "Welcome text", "text", ".gu-welcome", important=(FS,)),
    Element("user_row", "User list row", "button", ".gu-user-row", " label",
            important=("height", BG)),
    Element("other_user", "'Not listed?' link", "button", ".gu-other", " label"),
    Element("keypad_key", "Keypad key", "button", ".gu-key.gu-num", " label",
            important=("width", BG), essential=True),
    Element("method_button", "Login methods button", "button", ".gu-key.gu-method", " label"),
    Element("status_icons", "Status icons", "container", ".gu-status"),
    Element("date", "Date", "text", ".gu-date", important=(FS, C)),
    Element("weather_text", "Weather details", "text", ".gu-wtext"),
    Element("weather_icon", "Weather symbol", "drawn"),
    Element("fingerprint", "Fingerprint symbol", "drawn"),
    Element("loading", "Loading animation", "drawn", important=("width", C)),
    Element("menu_item", "Menus", "text", "menu menuitem", " label"),
    Element("tooltip", "Tooltips", "text", "tooltip", " label"),
):
    register(_e)


def welcome_item(item_id, kind, part="a"):
    """Welcome-screen items are made by the user, so they are registered at run
    time.  item_id is the item's saved id; the selector is the class
    that bind() puts on the label, so it does not depend on the item's place in
    the list. An item with two texts has two elements: welcome_<id> (part a)
    and welcome_<id>_b."""
    eid = "welcome_%s" % item_id + ("" if part == "a" else "_" + part)
    if eid not in ELEMENTS:
        item_id = str(item_id)
        label = ("Welcome item %d" % (int(item_id) + 1) if item_id.isdigit()
                 else "Welcome item") + " (%s)" % kind
        if part != "a":
            label += ", second text"
        register(Element(eid, label, "text", ".gu-e-" + eid,
                         important=(FS, C)))
    elif kind != "saved" and "(saved)" in ELEMENTS[eid].label:
        #  first made while reading the style file: give it its kind
        ELEMENTS[eid] = replace(ELEMENTS[eid], label=ELEMENTS[eid].label
                                .replace("(saved)", "(%s)" % kind))
    return ELEMENTS[eid]
