"""The GTK side of gu_style: the only module of the package that imports GTK.
The greeter imports it inside try/except; the root helper never does.

What it does for the greeter:
  * reads the style file (only if common.trust_problem() accepts it),
  * one CSS provider (APPLICATION+3) from generate(data, palette)["css"],
  * "layout": moves a widget out of its Box into a Canvas, keeping a
    placeholder of the same size so nothing else jumps,
  * "size": set_size_request,  "drawn": options of the drawn widgets,
  * animations: one tick callback plays frame() for every running animation.

RULE: with no style file, or an empty one, nothing here changes anything.
Every public method returns quietly on any error: a bad style file must never
stop a login.
"""
import os
import sys
import time
import traceback

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from .elements import ELEMENTS, welcome_item  # noqa: E402
from .engine import Store  # noqa: E402
from .generate import frame, generate  # noqa: E402

PRIO = Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
STYLE_PRIO = PRIO + 3          # the person's style (above palette +1, text +2)
ANIM_PRIO = PRIO + 5           # values of running animations
WIDGET_PRIO = 1000             # for widgets that carry their own provider (keypad)
OWN_PROVIDER = ("keypad_key", "method_button")
# animations that the greeter can switch off by a setting of 1.1
OFF_SWITCH = {"keypad_key": "pad_anim"}


def log(*a):
    print("gu_style:", *a, file=sys.stderr)


def _warn_once(seen, key, text):
    if key not in seen:
        seen.add(key)
        log(text)


class NoStyle:
    """Stand-in used when the package cannot be loaded: every call is a no-op."""
    active = False

    def __getattr__(self, name):
        return lambda *a, **k: None


class StyleGlue:
    active = True

    def __init__(self, greeter, path, trust, limits=None):
        self.g, self.path = greeter, path
        self.widgets = {}            # eid -> [(widget, root)]
        self.palette = None
        self.provider = self.anim_provider = None
        self.gen = {"css": "", "layout": {}, "size": {}, "drawn": {}}
        self.data = {"version": 1, "elements": {}}
        self.runs = []               # running animations
        self._tick_id = 0
        self._run_no = 0
        self._seen = set()
        self.canvas = None           # Canvas for floated login widgets
        self.lock_canvas = None
        self.floated = {}            # root -> placeholder or None
        self.limits = limits or {}
        self.connected = set()
        try:
            self._load(trust)
        except Exception:
            traceback.print_exc()

    # ------------------------------------------------------------ loading
    def _load(self, trust):
        if not os.path.exists(self.path):
            return
        why = trust(self.path)
        if why:
            log("style file ignored:", why)
            return
        store = Store(self.path, self.limits)
        for p in store.problems:
            log("style file:", p)
        self.store, self.data = store, store.data
        self.gen = generate(self.data, None)

    @property
    def has_data(self):
        return bool(self.data["elements"])

    def _anims(self, eid):
        return self.data["elements"].get(eid, {}).get("animations", [])

    # ------------------------------------------------------------ binding
    def bind(self, eid, widget, root=None):
        """Called by the greeter for every widget of a registered element:
        adds the class gu-e-<id> (searchable, and the element's own CSS hook)
        and remembers it. root = the widget to move (default: widget)."""
        try:
            if widget is None:
                return widget
            widget.get_style_context().add_class("gu-e-" + eid)
            self.widgets.setdefault(eid, []).append((widget, root or widget))
            if self.has_data and self._anims(eid):
                self._connect_events(eid, widget)
        except Exception:
            traceback.print_exc()
        return widget

    def bind_welcome(self, index, kind, part, widget, root=None):
        """Welcome items get their element at run time."""
        try:
            e = welcome_item(index, kind, part)
            return self.bind(e.id, widget, root)
        except Exception:
            traceback.print_exc()
            return widget

    # ---------------------------------------------------------------- CSS
    def set_palette(self, pal):
        """pal: the greeter's palette dict (c1, c2, c3) or None."""
        try:
            colours = [pal[k] for k in ("c1", "c2", "c3") if pal and k in pal] or None
            if colours == self.palette:
                return
            self.palette = colours
            if self.has_data:
                self.gen = generate(self.data, colours)
                self._install_css()
        except Exception:
            traceback.print_exc()

    def _install_css(self):
        css = self.gen["css"]
        scr = self.g.scr
        if self.provider:
            Gtk.StyleContext.remove_provider_for_screen(scr, self.provider)
            self.provider = None
        if css:
            p = Gtk.CssProvider()
            try:
                p.load_from_data(css.encode())
            except GLib.Error:
                traceback.print_exc()
                return
            Gtk.StyleContext.add_provider_for_screen(scr, p, STYLE_PRIO)
            self.provider = p
        self._own_providers()

    def _own_providers(self):
        """The keypad keys and the Login methods button carry their own
        provider at priority 900; the person's values for them are also given
        to those widgets (priority 1000) so that they win."""
        for eid in OWN_PROVIDER:
            if not self.data["elements"].get(eid, {}).get("props"):
                continue
            part = generate({"version": 1, "elements": {
                eid: self.data["elements"][eid]}}, self.palette)["css"]
            for w, _root in self.widgets.get(eid, []):
                old = getattr(w, "_gu_own", None)
                ctx = w.get_style_context()
                if old:
                    ctx.remove_provider(old)
                p = Gtk.CssProvider()
                try:
                    p.load_from_data(part.encode())
                except GLib.Error:
                    continue
                ctx.add_provider(p, WIDGET_PRIO)
                w._gu_own = p

    # ------------------------------------------------- after the UI is built
    def finish_build(self, login_page, lock_canvas, canvas_cls):
        """Called once, when both pages exist."""
        if not self.has_data:
            return
        try:
            self.lock_canvas = lock_canvas
            self.canvas = canvas_cls()
            login_page.add_overlay(self.canvas)
            login_page.set_overlay_pass_through(self.canvas, True)
            self.login_page = login_page
            self.gen = generate(self.data, self.palette)
            self._install_css()
            self._apply_sizes()
            self._apply_drawn()
            self._apply_layout()
            self.canvas.show()
            self._begin_events()
        except Exception:
            traceback.print_exc()

    def _apply_sizes(self):
        for eid, sz in self.gen["size"].items():
            for w, _root in self.widgets.get(eid, []):
                w.set_size_request(sz.get("width", -1), sz.get("height", -1))

    def drawn_value(self, eid, prop, default=None):
        return self.gen["drawn"].get(eid, {}).get(prop, default)

    def _apply_drawn(self):
        d = self.gen["drawn"]
        g = self.g
        for w, _r in self.widgets.get("avatar", []):
            v = d.get("avatar", {}).get("width")
            if v:
                w.size = int(v)
                w.set_size_request(int(v), int(v))
                w.queue_draw()
        for eid in ("weather_icon", "fingerprint"):
            for w, _r in self.widgets.get(eid, []):
                v = d.get(eid, {}).get("width")
                if v:
                    if hasattr(w, "set_size"):
                        w.set_size(int(v))
                    else:
                        w.size = int(v)
                        w.set_size_request(int(v), int(v))
                    w.queue_draw()
        col = d.get("background", {}).get("bg_color")
        if col and len(col) in (7, 9):
            try:
                g.bg.fill = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5))
                g.bg.queue_draw()
            except Exception:
                traceback.print_exc()

    # -------------------------------------------------------------- layout
    @staticmethod
    def _hex(v):
        return tuple(int(v[i:i + 2], 16) / 255.0 for i in (1, 3, 5))

    def loading_style(self, size, colour):
        """Size and colour of the loading animation (drawn element)."""
        w = self.drawn_value("loading", "width")
        c = self.drawn_value("loading", "color")
        try:
            if c and len(c) >= 7:
                colour = self._hex(c)
        except Exception:
            pass
        return (int(w) if w else size), colour

    def _apply_layout(self):
        for eid, pos in self.gen["layout"].items():
            for w, root in self.widgets.get(eid, []):
                self._place(eid, root, pos)

    def _place(self, eid, root, pos):
        """Puts root at pos (x %, y %, anchor, within) on the screen."""
        x, y, anchor = pos["x"], pos["y"], pos["anchor"]
        parent_eid = ELEMENTS[eid].parent
        if pos.get("within") == "parent" and parent_eid:
            ref = (self.widgets.get(parent_eid) or [(None, None)])[0][1]
        else:
            ref = None
        # welcome items already live in a Canvas: only change their entry
        lc = self.lock_canvas
        if lc is not None and any(e[0] is root for e in lc.entries):
            self._set_entry(lc, root, x, y, anchor)
            lc.queue_resize()
            return
        if not self._float_out(root, pos.get("space", "keep")):
            _warn_once(self._seen, eid, "%s cannot be moved: its parent is "
                       "not a Box or an Overlay (position ignored)" % eid)
            return
        self._set_entry(self.canvas, root, x, y, anchor, add=True)
        root.show()
        if ref is not None:
            def follow(*a, ref=ref, root=root):
                self._follow_parent(ref, root, x, y, anchor)
            ref.connect("size-allocate", follow)
            self.login_page.connect("size-allocate", follow)
        self.canvas.queue_resize()

    def _set_entry(self, canvas, root, x, y, anchor, add=False):
        from gdmuicommon import ANCHORS      # same module the greeter uses
        ax, ay = ANCHORS.get(anchor, (0.5, 0.5))
        for i, e in enumerate(canvas.entries):
            if e[0] is root:
                canvas.entries[i] = (root, x, y, ax, ay)
                canvas._last.pop(root, None)
                return
        if add:
            canvas.put(root, 0, 0)
            canvas.entries.append((root, x, y, ax, ay))

    def _follow_parent(self, ref, root, x, y, anchor):
        """within=parent: x and y are % of the parent element's box."""
        try:
            W, H = self.g.W, self.g.H
            pw, ph = ref.get_allocated_width(), ref.get_allocated_height()
            o = ref.translate_coordinates(self.login_page, 0, 0)
            if not o or not pw:
                return
            sx = (o[0] + pw * x / 100.0) * 100.0 / W
            sy = (o[1] + ph * y / 100.0) * 100.0 / H
            self._set_entry(self.canvas, root, sx, sy, anchor)
            self.canvas.queue_resize()
        except Exception:
            traceback.print_exc()

    def _float_out(self, root, space="keep"):
        """Takes root out of its parent. With space="keep" a Box gets a
        placeholder of the same size at the same place; with "release" it gets
        none, unless root is its only child (the Box must not collapse). An
        Overlay child just goes. Anything else: not supported (False).
        Animations use the default: they never give up a slot."""
        if root in self.floated:
            return True
        parent = root.get_parent()
        if parent is None:
            return False
        fade_parent = any(a in self.g.login_fade for a in self._ancestors(root))
        if isinstance(parent, Gtk.Box) and space == "release" \
                and len(parent.get_children()) > 1:
            parent.remove(root)
            self.floated[root] = None
        elif isinstance(parent, Gtk.Box):
            idx = parent.get_children().index(root)
            pack = parent.child_get_property(root, "pack-type")
            ex = parent.child_get_property(root, "expand")
            fi = parent.child_get_property(root, "fill")
            pad = parent.child_get_property(root, "padding")
            ph = Gtk.Box()
            ph.set_no_show_all(True)
            nat = root.get_preferred_size()[1]
            ph.set_size_request(nat.width, nat.height)
            ph.set_halign(root.get_halign())
            ph.set_valign(root.get_valign())
            ph.set_visible(root.get_visible())
            parent.remove(root)
            if pack == Gtk.PackType.END:
                parent.pack_end(ph, ex, fi, pad)
            else:
                parent.pack_start(ph, ex, fi, pad)
            parent.reorder_child(ph, idx)

            def mirror_size(w, alloc, ph=ph):
                nat = w.get_preferred_size()[1]          #  with margins
                if nat.width > 1 and nat.height > 1:
                    ph.set_size_request(nat.width, nat.height)
            root.connect("size-allocate", mirror_size)
            root.connect("notify::visible",
                         lambda w, _p, ph=ph: ph.set_visible(w.get_visible()))
            self.floated[root] = ph
        elif isinstance(parent, Gtk.Overlay) and parent.get_child() is not root:
            parent.remove(root)
            self.floated[root] = None
        else:
            return False
        if fade_parent:       # it must still fade away after a good login
            self.g.login_fade.append(root)
        return True

    @staticmethod
    def _ancestors(w):
        out, p = [], w.get_parent()
        while p is not None:
            out.append(p)
            p = p.get_parent()
        return out

    # ---------------------------------------------------------- animations
    def _begin_events(self):
        for eid in self.data["elements"]:
            if not self._anims(eid):
                continue
            for w, _root in self.widgets.get(eid, []):
                self._connect_events(eid, w)

    def _connect_events(self, eid, w):
        if (id(w), eid) in self.connected:
            return
        self.connected.add((id(w), eid))
        ons = {a["on"] for a in self._anims(eid)}
        if "hover" in ons:
            w.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK)
            w.connect("enter-notify-event",
                      lambda w_, ev, e=eid: self._fire_on(e, "hover", w_) or False)
        if "click" in ons or "active" in ons:
            w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK
                         | Gdk.EventMask.BUTTON_RELEASE_MASK)
            w.connect("button-press-event",
                      lambda w_, ev, e=eid: self._press(e, w_) or False)
            w.connect("button-release-event",
                      lambda w_, ev, e=eid: self._release(e, w_) or False)

    def _press(self, eid, w):
        self._fire_on(eid, "click", w)
        self._fire_on(eid, "active", w)

    def _release(self, eid, w):
        for r in list(self.runs):          # "active" = held down
            if r["eid"] == eid and r["widget"] is w and r["anim"]["on"] == "active":
                self._end(r)

    def fire(self, incident, lead_ms=0):
        """An incident of the whole greeter. lead_ms > 0: the real moment is
        that many ms from now (a 'login_shown' lead can start before)."""
        try:
            if not self.has_data:
                return
            for eid in self.data["elements"]:
                for w, root in self.widgets.get(eid, []):
                    self._fire_on(eid, incident, w, lead_ms)
        except Exception:
            traceback.print_exc()

    def _fire_on(self, eid, incident, widget, lead_ms=0):
        try:
            sw = OFF_SWITCH.get(eid)
            if sw and not self.g.cfg.get(sw):
                return
            for a in self._anims(eid):
                if a["on"] == incident:
                    self._start(eid, a, widget, lead_ms)
        except Exception:
            traceback.print_exc()

    def _start(self, eid, anim, widget, lead_ms=0):
        for r in self.runs:                # same animation again: restart
            if r["eid"] == eid and r["widget"] is widget and r["anim"] is anim:
                self._end(r)
                break
        root = next((rt for w, rt in self.widgets.get(eid, []) if w is widget), widget)
        self._run_no += 1
        run = {"eid": eid, "anim": anim, "widget": widget, "root": root,
               "t0": time.monotonic() + lead_ms / 1000.0, "n": self._run_no,
               "opacity": widget.get_opacity(),
               "req": widget.get_size_request(), "css": {}, "moved": False}
        widget.get_style_context().add_class("gu-run-%d" % run["n"])
        self.runs.append(run)
        if not self._tick_id:
            self._tick_id = self.g.add_tick_callback(self._on_tick)

    def _real_pos(self, root):
        o = root.translate_coordinates(self.g, root.get_allocated_width() // 2,
                                       root.get_allocated_height() // 2)
        if not o:
            return {"x": 50.0, "y": 50.0}
        return {"x": o[0] * 100.0 / max(1, self.g.W), "y": o[1] * 100.0 / max(1, self.g.H)}

    def _on_tick(self, widget, clock):
        now = time.monotonic()
        rules = []
        for r in list(self.runs):
            try:
                ms = (now - r["t0"]) * 1000.0
                real = None
                if "move" in r["anim"]:
                    if "real" not in r:       # measured once, before it moves
                        if r["root"].get_allocated_width() <= 1:
                            continue          # not on screen yet
                        r["real"] = self._real_pos(r["root"])
                        r["orig"] = self._entry_of(r["root"])
                    real = r["real"]
                vals = frame(r["anim"], ms, real, self.palette)
            except Exception:
                traceback.print_exc()
                self._end(r)
                continue
            if vals is None:
                if ms > 0 and self._finished(r, ms):
                    self._end(r)
                continue
            self._apply_values(r, vals, rules)
        self._set_anim_css(rules)
        if not self.runs:
            self._tick_id = 0
            return False
        return True

    @staticmethod
    def _finished(r, ms):
        a = r["anim"]
        return bool(a["times"]) and ((ms - a["delay"] + a["lead"]) * a.get("speed", 1)
                                     >= a["duration"] * a["times"])

    def _apply_values(self, r, vals, rules):
        w, n = r["widget"], r["n"]
        decl = []
        for prop, v in vals.items():
            if prop == "opacity":
                w.set_opacity(max(0.0, min(1.0, v)))
            elif prop == "x":
                continue
            elif prop == "y":
                self._move(r, vals["x"], v)
            elif prop in ("width", "height"):
                cur = list(w.get_size_request())
                cur[0 if prop == "width" else 1] = int(v)
                w.set_size_request(*cur)
            elif prop in ("color", "bg_color"):
                c = v if isinstance(v, str) and v.startswith("#") else None
                if c:
                    d = "color: %s;" % self._rgba(c) if prop == "color" else \
                        "background-image: none; background-color: %s;" % self._rgba(c)
                    decl.append(d)
            elif prop == "font_size":
                decl.append("font-size: %dpx;" % round(v))
            elif prop in ("padding", "margin"):
                decl.append("%s: %s;" % (prop, " ".join("%dpx" % round(x) for x in v)))
            elif prop == "border_radius":
                decl.append("border-radius: %dpx;" % round(v))
        if decl:
            body = " ".join(decl)
            rules.append(".gu-run-%d, .gu-run-%d label { %s }" % (n, n, body))

    @staticmethod
    def _rgba(c):
        if len(c) == 9:
            r, g, b, a = (int(c[i:i + 2], 16) for i in (1, 3, 5, 7))
            return "rgba(%d,%d,%d,%.3f)" % (r, g, b, a / 255.0)
        return c

    def _entry_of(self, root):
        for cv in (self.lock_canvas, self.canvas):
            for e in (cv.entries if cv else []):
                if e[0] is root:
                    return (cv, e)
        return None

    def _move(self, r, x, y):
        root = r["root"]
        if root not in self.floated and not (
                self.lock_canvas and any(e[0] is root for e in self.lock_canvas.entries)):
            if not self._float_out(root):
                return
            self._set_entry(self.canvas, root, x, y, "center", add=True)
            root.show()
        cv = self.lock_canvas if (self.lock_canvas and any(
            e[0] is root for e in self.lock_canvas.entries)) else self.canvas
        self._set_entry(cv, root, x, y, "center")
        cv.queue_resize()
        r["moved"] = True

    def _set_anim_css(self, rules):
        text = "\n".join(rules)
        if text == getattr(self, "_anim_css", ""):
            return
        self._anim_css = text
        if self.anim_provider:
            Gtk.StyleContext.remove_provider_for_screen(self.g.scr, self.anim_provider)
            self.anim_provider = None
        if text:
            p = Gtk.CssProvider()
            try:
                p.load_from_data(text.encode())
            except GLib.Error:
                return
            Gtk.StyleContext.add_provider_for_screen(self.g.scr, p, ANIM_PRIO)
            self.anim_provider = p

    def _end(self, r):
        """Back to the real values."""
        if r in self.runs:
            self.runs.remove(r)
        w = r["widget"]
        try:
            if r.get("moved"):               # back to where it really is
                orig = r.get("orig")
                if orig:
                    cv, e = orig
                    self._set_entry(cv, e[0], e[1], e[2], "center")
                    cv.entries[[x[0] for x in cv.entries].index(e[0])] = e
                    cv._last.pop(e[0], None)
                    cv.queue_resize()
                elif r.get("real"):
                    self._move(r, r["real"]["x"], r["real"]["y"])
            w.get_style_context().remove_class("gu-run-%d" % r["n"])
            if "opacity" in {c["prop"] for c in r["anim"]["changes"]}:
                w.set_opacity(r["opacity"])
            if {"width", "height"} & {c["prop"] for c in r["anim"]["changes"]}:
                w.set_size_request(*r["req"])
        except Exception:
            traceback.print_exc()

    def stop_all(self):
        for r in list(self.runs):
            self._end(r)

    def dispose(self):
        """Before the preview builds its widgets again: stop the animations
        and take this object's CSS off the screen."""
        try:
            self.stop_all()
            if self._tick_id:
                self.g.remove_tick_callback(self._tick_id)
                self._tick_id = 0
            self._set_anim_css([])
            if self.provider:
                Gtk.StyleContext.remove_provider_for_screen(self.g.scr, self.provider)
                self.provider = None
        except Exception:
            traceback.print_exc()
