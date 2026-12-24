""""Elements" tab of the settings app: one row per element of the
login screen and one shared pencil window built from the element's kind."""
import json

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

from gdmui_i18n import _  # noqa: E402
from gu_style import forms  # noqa: E402
from gu_style.elements import ELEMENTS  # noqa: E402
from gu_style.engine import ANCHORS, INCIDENTS, MOVES, Invalid, Store  # noqa: E402

STYLE_FILE = "/etc/lightdm/gdm-ui-greeter-style.json"
NAMES = {"font_size": "Font size (px)", "font_family": "Font family",
         "color": "Text / drawing colour", "bg_color": "Background colour",
         "color.hover": "Text colour, pointer over", "color.active": "Text colour, held down",
         "bg_color.hover": "Background, pointer over", "bg_color.active": "Background, held down",
         "width": "Width (px)", "height": "Height (px)", "padding": "Padding (px)",
         "margin": "Margin (px)", "border_radius": "Corner radius (px)"}
GROUPS = (("Text", ("font_size", "font_family")),
          ("Size and spacing", ("width", "height", "padding", "margin", "border_radius")),
          ("Colour and background", ("color", "color.hover", "color.active",
                                     "bg_color", "bg_color.hover", "bg_color.active")))


class StyleState:
    """The person's style as it is being edited."""

    def __init__(self, path=STYLE_FILE):
        self.store = Store(path)
        self.saved = self.text()

    def text(self):
        e = self.store.data["elements"]
        return json.dumps({"version": 1, "elements": {
            k: v for k, v in e.items() if v.get("props") or v.get("animations")}},
            sort_keys=True)

    def dirty(self):
        return self.text() != self.saved

    def write(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.text())


def scrolled(child):
    sw = Gtk.ScrolledWindow()
    sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    sw.add(child)
    return sw


def column():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_border_width(12)
    return box


def line(*widgets):
    box = Gtk.Box(spacing=8)
    for w in widgets:
        box.pack_start(w, False, False, 0)
    return box


def label(text):
    lab = Gtk.Label(label=text)
    lab.set_xalign(0)
    lab.set_line_wrap(True)
    return lab


def combo(items, active):
    c = Gtk.ComboBoxText()
    for key, name in items:
        c.append(key, name)
    c.set_active_id(active)
    return c


def spin(lo, hi, v, step=1):
    s = Gtk.SpinButton.new_with_range(lo, hi, step)
    s.set_value(v)
    return s


def entry(text="", chars=8):
    e = Gtk.Entry()
    e.set_width_chars(chars)
    e.set_text(text)
    return e


def words(key):
    return _(key.replace("_", " ").capitalize())


class PencilDialog(Gtk.Dialog):
    """Edits one element. Nothing changes until OK; an unticked property is
    left to the greeter (the older settings)."""

    def __init__(self, parent, eid, state, old_value, extra=(), hide=(),
                 on_ok=None, set_old=None):
        super().__init__(title=_(ELEMENTS[eid].label), transient_for=parent, modal=True)
        self.set_default_size(660, 460)   #  five tabs fit
        self.eid, self.state, self.old_value = eid, state, old_value
        self.set_old = set_old
        saved = state.store.data["elements"].get(eid, {})
        self.props = dict(saved.get("props", {}))
        self.getters = {}           # key -> (tick, function giving the value)
        self.anims = []
        self.add_button(_("Reset this element"), Gtk.ResponseType.REJECT)
        self.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        self.add_button(_("OK"), Gtk.ResponseType.OK)
        nb = Gtk.Notebook()
        nb.set_scrollable(True)
        self.on_ok = on_ok
        have = [k for k in forms.keys(eid) if k not in hide or k in self.props]
        for title, widget in extra:
            nb.append_page(scrolled(widget), Gtk.Label(label=title))
        for title, group in GROUPS:
            mine = [k for k in group if k in have]
            if mine:
                box = column()
                for k in mine:
                    box.pack_start(self.prop_row(k), False, False, 0)
                nb.append_page(scrolled(box), Gtk.Label(label=_(title)))
        if "position" in have:
            nb.append_page(scrolled(self.position_page()), Gtk.Label(label=_("Position")))
        nb.append_page(scrolled(self.anim_page(saved.get("animations", []))),
                       Gtk.Label(label=_("Animation")))
        self.error = label("")
        area = self.get_content_area()
        area.pack_start(nb, True, True, 0)
        area.pack_start(self.error, False, False, 4)
        self.show_all()

    def present_default(self, key):
        old = forms.OLD_KEYS.get((self.eid, key))
        if old:
            return _("Now: %s") % forms.show_old(self.old_value(old), old)
        return _("Greeter default")

    def prop_row(self, key):
        tick = Gtk.CheckButton(label=_(NAMES[key]))
        tick.set_size_request(210, -1)
        tick.set_active(key in self.props)
        v = self.props.get(key)
        prop = key.partition(".")[0]
        if prop in ("color", "bg_color"):
            pal = combo((("own", _("Own colour")), ("palette:1", _("Palette 1")),
                         ("palette:2", _("Palette 2")), ("palette:3", _("Palette 3"))),
                        v if str(v).startswith("palette:") else "own")
            btn = Gtk.ColorButton()
            btn.set_use_alpha(True)
            rgba = Gdk.RGBA()
            h = v if str(v).startswith("#") else "#ffffff"
            rgba.parse("#" + h[1:7])
            if len(h) == 9:
                rgba.alpha = int(h[7:], 16) / 255.0
            btn.set_rgba(rgba)
            btn.connect("color-set", lambda *a: (pal.set_active_id("own"),
                                                 tick.set_active(True)))
            pal.connect("changed", lambda *a: tick.set_active(True))
            editor = line(btn, pal)

            def get():
                if pal.get_active_id() != "own":
                    return pal.get_active_id()
                c = btn.get_rgba()
                return "#%02x%02x%02x%02x" % tuple(
                    int(round(n * 255)) for n in (c.red, c.green, c.blue, c.alpha))
        else:
            old = forms.OLD_KEYS.get((self.eid, key))
            start = forms.show(v) if v is not None else (
                forms.show_old(self.old_value(old), old) if old else "")
            text = entry(start)
            if prop in ("padding", "margin"):
                text.set_placeholder_text("8 12")
            elif prop in ("width", "height"):
                text.set_placeholder_text(_("px or auto"))
            text.connect("changed", lambda *a: tick.set_active(True))
            editor, get = text, text.get_text
        reset = Gtk.Button.new_from_icon_name("edit-undo-symbolic", Gtk.IconSize.BUTTON)
        reset.set_tooltip_text(_("Back to the default"))
        old = forms.OLD_KEYS.get((self.eid, key))
        if old:     #  this box is the only editor of the setting
            def back(*a):
                editor.set_text(forms.show_old(forms.OLD_RANGE[old][2], old))
                tick.set_active(True)
            reset.connect("clicked", back)
        else:
            reset.connect("clicked", lambda *a: tick.set_active(False))
        self.getters[key] = (tick, get)
        return line(tick, editor, reset, label(self.present_default(key)))

    def position_page(self):
        box = column()
        v = self.props.get("position")
        tick = Gtk.CheckButton(label=_("Place it myself (off = normal layout)"))
        tick.set_active(v is not None)
        v = v or {}
        anchor = combo([(a, words(a)) for a in ANCHORS], v.get("anchor", "center"))
        x, y = spin(0, 100, v.get("x", 50)), spin(0, 100, v.get("y", 50))
        within = combo((("screen", _("Of the screen")), ("parent", _("Of its parent"))),
                       v.get("within", "screen"))
        keep = Gtk.RadioButton.new_with_label(None, _("Keep its space"))
        release = Gtk.RadioButton.new_with_label_from_widget(keep, _("Give up its space"))
        release.set_active(v.get("space") == "release")
        rows = [tick, line(label(_("Anchor point")), anchor),
                line(label("X %"), x, label("Y %"), y)]
        if forms.has_parent_choice(self.eid):
            rows.append(line(label(_("Percent")), within))
        rows.append(line(keep, release))
        for w in rows:
            box.pack_start(w, False, False, 0)
        self.getters["position"] = (tick, lambda: {
            "x": x.get_value_as_int(), "y": y.get_value_as_int(),
            "anchor": anchor.get_active_id(), "within": within.get_active_id(),
            "space": "release" if release.get_active() else "keep"})
        return box

    def anim_page(self, anims):
        box = column()
        holder = column()
        add = Gtk.Button(label=_("Add animation"))
        add.connect("clicked", lambda *a: (self.add_anim(holder, {}), holder.show_all()))
        box.pack_start(add, False, False, 0)
        box.pack_start(holder, False, False, 0)
        for a in anims:
            self.add_anim(holder, a)
        return box

    def add_anim(self, holder, a):
        frame = Gtk.Frame()
        box = column()
        frame.add(box)
        on = combo([(i, words(i)) for i in INCIDENTS], a.get("on", "login_shown"))
        duration = spin(1, 60000, a.get("duration", 250), 50)
        delay = spin(0, 60000, a.get("delay", 0), 50)
        lead = spin(0, 60000, a.get("lead", 0), 50)
        times = spin(0, 1000, a.get("times", 1))
        speed = Gtk.SpinButton.new_with_range(0.25, 4, 0.25)
        speed.set_digits(2)
        speed.set_value(a.get("speed", 1))
        move = a.get("move", {})
        kinds = [("none", _("No movement"))] + [(m, words(m)) for m in MOVES]
        mtype = combo(kinds, move.get("type", "none"))
        points = {}
        for end in ("from", "to"):
            p = move.get(end, {})
            points[end] = (spin(-100, 200, p.get("x", 50)), spin(-100, 200, p.get("y", 50)))
        rows = column()
        rows.set_border_width(0)
        changes = []

        def add_change(c):
            if len(changes) >= 10:
                return
            prop = combo([(p, words(p)) for p in forms.animatable(self.eid)],
                         c.get("prop", "opacity"))
            start = entry(forms.show(c.get("from", "0")), 7)
            stop = entry(forms.show(c.get("to", "1")), 7)
            item = (prop, start, stop)
            drop = Gtk.Button.new_from_icon_name("list-remove-symbolic", Gtk.IconSize.BUTTON)
            row = line(prop, label(_("from")), start, label(_("to")), stop, drop)
            drop.connect("clicked", lambda *x: (changes.remove(item), row.destroy()))
            changes.append(item)
            rows.pack_start(row, False, False, 0)
            row.show_all()

        for c in a.get("changes", []):
            add_change(c)
        more = Gtk.Button(label=_("Add change"))
        more.connect("clicked", lambda *x: add_change({}))
        remove = Gtk.Button(label=_("Remove animation"))
        parts = [line(label(_("When")), on, label(_("Times (0 = loop)")), times),
                 line(label(_("Duration ms")), duration, label(_("Delay ms")), delay),
                 line(label(_("Start early ms")), lead,
                      label(_("Speed (1 = normal)")), speed), rows, line(more, remove)]
        if "position" in forms.applicable(self.eid):
            parts.insert(3, line(mtype))
            for end in ("from", "to"):
                px, py = points[end]
                parts.insert(4 if end == "from" else 5,
                             line(label(_("Marked point, " + end) + " X %"), px,
                                  label("Y %"), py))
        for w in parts:
            box.pack_start(w, False, False, 0)

        def get():
            out = {"on": on.get_active_id(), "duration": duration.get_value_as_int(),
                   "delay": delay.get_value_as_int(), "lead": lead.get_value_as_int(),
                   "times": times.get_value_as_int(), "changes": [],
                   "speed": round(speed.get_value(), 2)}
            for prop, start, stop in changes:
                p = prop.get_active_id()
                out["changes"].append({"prop": p,
                                       "from": forms.parse(self.eid, p, start.get_text()),
                                       "to": forms.parse(self.eid, p, stop.get_text())})
            kind = mtype.get_active_id()
            if kind != "none":
                out["move"] = {"type": kind}
                for end in ("from", "to"):
                    out["move"][end] = {"x": points[end][0].get_value_as_int(),
                                        "y": points[end][1].get_value_as_int()}
            return out

        record = [get]
        self.anims.append(record)
        remove.connect("clicked", lambda *x: (self.anims.remove(record), frame.destroy()))
        holder.pack_start(frame, False, False, 0)

    def commit(self):
        """True when everything was accepted and stored in the state."""
        props = dict(self.props)         # keeps values this window cannot show
        store = self.state.store
        try:
            writes = []                          #  older settings
            for key, (tick, get) in self.getters.items():
                old = forms.OLD_KEYS.get((self.eid, key))
                if old and self.set_old:
                    if tick.get_active():
                        writes.append((old, forms.old_number(old, get())))
                    props.pop(key, None)
                elif not tick.get_active():
                    props.pop(key, None)
                elif key == "position":
                    props[key] = get()
                else:
                    props[key] = forms.parse(self.eid, key, get())
            anims = [get[0]() for get in self.anims]
            before = store.data["elements"].get(self.eid)
            store.reset(self.eid)
            try:
                for k, v in props.items():
                    store.set(self.eid, k, v)
                store.set_animations(self.eid, anims)
            except Invalid:
                store.reset(self.eid)
                if before is not None:
                    store.data["elements"][self.eid] = before
                raise
        except Invalid as err:
            self.error.set_text(str(err))
            return False
        for old, n in writes:
            self.set_old(old, n)
        return True

    def edit(self):
        while True:
            r = self.run()
            if r == Gtk.ResponseType.REJECT:
                self.state.store.reset(self.eid)
                if self.set_old:
                    for (eid, _k), old in forms.OLD_KEYS.items():
                        if eid == self.eid:
                            self.set_old(old, forms.OLD_RANGE[old][2])
                break
            if r != Gtk.ResponseType.OK:
                break
            if self.commit():
                if self.on_ok:
                    self.on_ok()
                break
        self.destroy()


class ElementsPage(Gtk.Box):
    def __init__(self, window, state, get_old, set_old):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.set_border_width(12)
        self.window, self.state = window, state
        self.get_old, self.set_old = get_old, set_old
        self.rows, self.switches, self.syncing = {}, {}, False
        self.quicks = {}
        find = Gtk.SearchEntry()
        find.set_placeholder_text(_("Search elements"))
        self.pack_start(find, False, False, 0)
        lb = Gtk.ListBox()
        lb.set_selection_mode(Gtk.SelectionMode.NONE)
        for eid in forms.LOGIN:
            row = Gtk.ListBoxRow()
            row.name_text = _(ELEMENTS[eid].label)
            box = Gtk.Box(spacing=10)
            box.set_border_width(6)
            text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            text.pack_start(label(row.name_text), False, False, 0)
            info = label("")
            info.get_style_context().add_class("dim-label")
            text.pack_start(info, False, False, 0)
            box.pack_start(text, True, True, 0)
            for prop in ELEMENTS[eid].important:
                if prop in forms.applicable(eid):
                    box.pack_start(self.captioned(eid, prop), False, False, 0)
            key = forms.SWITCH.get(eid)
            if key:
                sw = Gtk.Switch()
                sw.set_valign(Gtk.Align.CENTER)
                sw.connect("notify::active", self.switched, key)
                self.switches[key] = sw
                box.pack_start(sw, False, False, 0)
            pen = Gtk.Button.new_from_icon_name("document-edit-symbolic", Gtk.IconSize.BUTTON)
            pen.set_valign(Gtk.Align.CENTER)
            pen.set_tooltip_text(_("Edit look: %s") % row.name_text)
            pen.get_accessible().set_name(_("Edit look: %s") % row.name_text)
            pen.connect("clicked", self.pencil, eid)
            box.pack_start(pen, False, False, 0)
            row.add(box)
            lb.add(row)
            self.rows[eid] = info
        lb.set_filter_func(lambda r: find.get_text().lower() in r.name_text.lower())
        find.connect("search-changed", lambda *a: lb.invalidate_filter())
        self.pack_start(scrolled(lb), True, True, 0)
        everything = Gtk.Button(label=_("Reset all element looks"))
        everything.connect("clicked", self.reset_all)
        self.pack_start(line(everything), False, False, 0)
        self.connect("map", lambda *a: self.refresh())

    def captioned(self, eid, prop):
        """The small control with its name above it."""
        cap = Gtk.Label(label={"width": _("Width"), "height": _("Height"),
                               "font_size": _("Size"), "color": _("Colour"),
                               "bg_color": _("Background")}.get(prop, _(NAMES[prop])))
        cap.get_style_context().add_class("dim-label")
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        col.set_valign(Gtk.Align.CENTER)
        col.pack_start(cap, False, False, 0)
        col.pack_start(self.quick(eid, prop), False, False, 0)
        return col

    def quick(self, eid, prop):
        """A small control for one important property."""
        if prop in ("color", "bg_color"):
            w = Gtk.ColorButton()
            w.set_use_alpha(True)

            def picked(b):
                c = b.get_rgba()
                self.quick_put(eid, prop, "#%02x%02x%02x%02x" % tuple(
                    int(round(n * 255))
                    for n in (c.red, c.green, c.blue, c.alpha)))
            w.connect("color-set", picked)
        else:
            w = entry("", 5)
            w.connect("activate", lambda e: self.quick_put(eid, prop, e.get_text()))
            w.connect("focus-out-event", lambda e, _ev:
                      self.quick_put(eid, prop, e.get_text()))
        w.set_valign(Gtk.Align.CENTER)
        w.set_tooltip_text(_(NAMES[prop]))
        w.get_accessible().set_name("%s: %s" % (_(ELEMENTS[eid].label), _(NAMES[prop])))
        self.quicks[(eid, prop)] = w
        return w

    def quick_put(self, eid, prop, text):
        if self.syncing:
            return False
        try:
            old = forms.OLD_KEYS.get((eid, prop))
            if old:
                if str(text).strip():
                    self.set_old(old, forms.old_number(old, text))
                    if prop in self.state.store.data["elements"].get(eid, {}).get("props", {}):
                        self.state.store.reset(eid, prop)
            else:
                forms.quick_set(self.state.store, eid, prop, text)
            error = ""
        except Invalid as err:
            error = str(err)
        self.refresh()
        if error:
            self.rows[eid].set_text(error)
        return False

    def refresh(self):
        self.syncing = True
        for (eid, prop), w in self.quicks.items():
            v = self.state.store.data["elements"].get(eid, {}).get("props", {}).get(prop)
            if prop in ("color", "bg_color"):
                rgba = Gdk.RGBA()
                h = v if str(v).startswith("#") else "#ffffff"
                rgba.parse(h[:7])
                if len(h) == 9:
                    rgba.alpha = int(h[7:], 16) / 255.0
                w.set_rgba(rgba)
            else:
                old = forms.OLD_KEYS.get((eid, prop))
                if v is None and old:
                    w.set_text(forms.show_old(int(self.get_old(old)), old))
                else:
                    w.set_text("" if v is None else forms.show(v))
        for eid, info in self.rows.items():
            info.set_text(forms.summary(self.state.store.data, eid) or _("Default"))
        for key, sw in self.switches.items():
            sw.set_active(bool(self.get_old(key)))
        self.syncing = False

    def switched(self, sw, _pspec, key):
        if not self.syncing:
            self.set_old(key, sw.get_active())

    def pencil(self, _button, eid):
        PencilDialog(self.window, eid, self.state, self.get_old,
                     set_old=self.set_old).edit()
        self.refresh()

    def reset_all(self, *a):
        ask = Gtk.MessageDialog(transient_for=self.window, modal=True,
                                message_type=Gtk.MessageType.QUESTION,
                                buttons=Gtk.ButtonsType.OK_CANCEL,
                                text=_("Reset the look of every element?"))
        if ask.run() == Gtk.ResponseType.OK:
            self.state.store.reset()
            for old in forms.OLD_KEYS.values():          #  sizes too
                self.set_old(old, forms.OLD_RANGE[old][2])
        ask.destroy()
        self.refresh()
