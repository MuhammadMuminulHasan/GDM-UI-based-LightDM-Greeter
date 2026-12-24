"""A small stateful stand-in for GTK3, only to run the settings code without it.
It cannot find wrong GTK method names or layout faults."""
import os, types

TIMERS, IDLE = [], []
RESPONSES = []          # answers for the next Dialog.run() calls


class Any:
    """Any constant or helper that the code does not depend on."""
    def __init__(self, *a, **k): pass
    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        v = Any(); setattr(self, n, v); return v
    def __call__(self, *a, **k): return Any()
    def __iter__(self): return iter(())
    def __int__(self): return 0


class Widget:
    def __init__(self, *a, **kw):
        self._children, self._parent, self._sig = [], None, {}
        self._visible, self._no_show_all, self._sensitive = False, False, True
        self._name_page = None
        self._props = dict(kw)
        self._text = kw.get("label", "")
    def __getattr__(self, n):
        if n.startswith(("set_", "add_events", "queue_", "drag_", "grab_",
                         "set", "override_", "modify_", "enable_", "realize",
                         "present", "resize", "pack_", "reorder", "select",
                         "expand_", "append_column", "add_attribute",
                         "add_button", "add_filter", "add_pattern",
                         "add_mime_type", "add_accelerator", "do_", "attach_to")):
            return lambda *a, **k: None
        raise AttributeError("%s has no %s" % (type(self).__name__, n))
    def connect(self, name, cb, *extra):
        self._sig.setdefault(name, []).append((cb, extra)); return 1
    def emit(self, name, *args):
        out = None
        for cb, extra in list(self._sig.get(name, ())):
            out = cb(self, *args, *extra)
        return out
    def add(self, w):
        w._parent = self; self._children.append(w)
    def pack_start(self, w, *a): self.add(w)
    def pack_end(self, w, *a): self.add(w)
    def reorder_child(self, *a): pass
    def remove(self, w):
        if w in self._children:
            self._children.remove(w); w._parent = None
    def get_children(self): return list(self._children)
    def get_child(self): return self._children[0] if self._children else None
    def get_parent(self): return self._parent
    def destroy(self):
        for c in list(self._children): c.destroy()
        if self._parent and self in self._parent._children:
            self._parent._children.remove(self)
        self.emit("destroy")
    def show(self): self._visible = True
    def hide(self): self._visible = False
    def set_visible(self, v): self._visible = bool(v)
    def get_visible(self): return self._visible
    def get_mapped(self): return self._visible
    def set_no_show_all(self, v): self._no_show_all = v
    def show_all(self):
        if self._no_show_all: return
        self._visible = True
        for c in self._children: c.show_all()
    def set_sensitive(self, v): self._sensitive = bool(v)
    def get_sensitive(self): return self._sensitive
    def get_style_context(self): return Any()
    def get_accessible(self): return Any()
    def get_allocated_width(self): return 300
    def get_allocated_height(self): return 180
    def set_label(self, t): self._text = t
    def get_label(self): return self._text
    def set_text(self, t):
        if not isinstance(t, str): raise TypeError("set_text(%r)" % (t,))
        self._text = t
    def set_markup(self, t): self._text = t
    def get_text(self): return self._text
    def translate_coordinates(self, *a): return (0, 0)
    def get_vadjustment(self): return Any()
    def child_get_property(self, child, name):
        return child._pos[0 if name == "left-attach" else 1]


class Container(Widget): pass
class Window(Widget): pass
class Box(Widget): pass
class Label(Widget): pass
class Separator(Widget): pass
class Frame(Widget): pass
class Image(Widget): pass
class EventBox(Widget): pass
class Expander(Widget): pass
class DrawingArea(Widget): pass
class ScrolledWindow(Widget): pass
class Menu(Widget):
    def append(self, w): self.add(w)
class MenuItem(Widget): pass
class MenuButton(Widget): pass
class FlowBox(Widget): pass
class IconView(Widget):
    def get_cells(self): return []
    def get_selected_items(self): return []
    def unselect_all(self): pass
class Button(Widget):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.add(Label(label=kw.get("label", "")))
    @classmethod
    def new_from_icon_name(cls, *a): return cls()
    def click(self): self.emit("clicked")


class CheckButton(Button):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw); self._active = False
    def get_active(self): return self._active
    def set_active(self, v):
        v = bool(v)
        if v != self._active:
            self._active = v; self.emit("toggled")


class RadioButton(CheckButton):
    def __init__(self, group=None, **kw):
        super().__init__(**kw)
        if group is None: self._group = [self]; self._active = True
        else: self._group = group._group; self._group.append(self)
    @classmethod
    def new_with_label(cls, g, label): return cls(None, label=label)
    @classmethod
    def new_with_label_from_widget(cls, g, label): return cls(g, label=label)
    @classmethod
    def new_from_widget(cls, g): return cls(g)
    def set_active(self, v):
        if v and not self._active:
            for o in self._group:
                if o is not self and o._active:
                    o._active = False; o.emit("toggled")
            self._active = True; self.emit("toggled")


class Switch(Widget):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw); self._active = False
    def get_active(self): return self._active
    def set_active(self, v):
        v = bool(v)
        if v != self._active:
            self._active = v; self.emit("notify::active", None)


class Entry(Widget):
    def set_text(self, t):
        if not isinstance(t, str): raise TypeError("set_text(%r)" % (t,))
        if t != self._text:
            self._text = t; self.emit("changed"); self.emit("search-changed")
class SearchEntry(Entry): pass


class Range(Widget):
    def __init__(self, lo=0, hi=1, step=1):
        super().__init__(); self.lo, self.hi, self._v = lo, hi, lo
        self._digits = 0 if float(step).is_integer() else 2
    @classmethod
    def new_with_range(cls, *a):
        return cls(*a[-3:])
    def set_digits(self, d): self._digits = d
    _twins = None
    def get_adjustment(self): return self
    def set_adjustment(self, other):
        if other._twins is None: other._twins = [other]
        other._twins.append(self); self._twins = other._twins; self._v = other._v
    def set_value(self, v):
        v = round(float(max(self.lo, min(self.hi, v))), self._digits)
        if v != self._v:
            for w in self._twins or [self]:
                w._v = v; w.emit("value-changed")
    def get_value(self): return self._v
    def get_value_as_int(self): return int(round(self._v))
class SpinButton(Range): pass
class Scale(Range):
    @classmethod
    def new(cls, o, adj):
        s = cls(adj.lo, adj.hi, 0.05); s.set_adjustment(adj); return s


class ComboBoxText(Widget):
    def __init__(self, *a, **kw):
        super().__init__(); self.items, self._id = [], None
    def append(self, k, n): self.items.append((k, n))
    def append_text(self, n): self.items.append((n, n))
    def remove_all(self): self.items, self._id = [], None
    def set_active_id(self, k):
        if k is None or k not in [i for i, _n in self.items]: return False
        if k != self._id: self._id = k; self.emit("changed")
        return True
    def set_active(self, n):
        if 0 <= n < len(self.items): self.set_active_id(self.items[n][0])
    def get_active_id(self): return self._id
    def get_active_text(self):
        return dict(self.items).get(self._id)
    def get_cells(self): return [Any()]
    def get_child(self): return Any()
class ComboBox(ComboBoxText): pass


class ColorButton(Widget):
    def __init__(self, *a, **kw):
        super().__init__(); self._rgba = RGBA()
    def set_rgba(self, c): self._rgba = c
    def get_rgba(self): return self._rgba


class RGBA:
    def __init__(self, *a): self.red = self.green = self.blue = self.alpha = 1.0
    def parse(self, s):
        self.red, self.green, self.blue = (int(s[i:i+2], 16)/255 for i in (1, 3, 5))
        return True


class FileChooserButton(Widget):
    _file = None
    def set_filename(self, f): self._file = f
    def get_filename(self): return self._file
    def unselect_all(self): self._file = None


class Grid(Widget):
    def attach(self, w, c, r, *a):
        w._pos = (c, r); self.add(w)
    def get_child_at(self, c, r):
        return next((w for w in self._children if w._pos == (c, r)), None)


class Notebook(Widget):
    def __init__(self, *a, **kw):
        super().__init__(); self.tabs, self.cur = [], 0
    def append_page(self, w, lab): self.tabs.append(lab); self.add(w)
    def get_n_pages(self): return len(self._children)
    def get_nth_page(self, i): return self._children[i]
    def get_tab_label_text(self, w):
        return self.tabs[self._children.index(w)].get_text()
    def set_current_page(self, i): self.cur = i


class Stack(Widget):
    def __init__(self, *a, **kw):
        super().__init__(); self.pages, self.cur = {}, None
    def add_titled(self, w, name, title):
        self.pages[name] = w; self.add(w)
        self.cur = self.cur or name
    def child_get_property(self, child, name):
        return next(n for n, w in self.pages.items() if w is child)
    def add_named(self, w, name): self.add_titled(w, name, name)
    def get_child_by_name(self, n): return self.pages.get(n)
    def get_visible_child_name(self): return self.cur
    def set_visible_child_name(self, n):
        if n != self.cur:
            self.cur = n; self.emit("notify::visible-child-name", None)


class ListBoxRow(Widget): pass
class ListBox(Widget):
    def get_row_at_index(self, i):
        return self._children[i] if i < len(self._children) else None
    def select_row(self, r): pass
    def invalidate_filter(self): pass


class TreePath:
    def __init__(self, i): self.i = i
    def get_indices(self): return [self.i]
class ListStore(list):
    def __init__(self, *t): super().__init__()
    def append(self, row): super().append(list(row))
class Selection(Widget):
    def __init__(self, model):
        super().__init__(); self.model, self.i = model, None
    def select_path(self, p):
        self.i = p.i; self.emit("changed")
    def get_selected(self):
        model = types.SimpleNamespace(get_path=lambda it: TreePath(it))
        return model, self.i
class TreeView(Widget):
    def __init__(self, model=None, **kw):
        super().__init__(); self.sel = Selection(model)
    def get_selection(self): return self.sel
class TreeViewColumn(Widget): pass
class CellRendererText(Widget): pass


class Buffer(Widget):
    def set_text(self, t): self._text = t; self.emit("changed")
    def get_text(self, *a): return self._text
    def get_start_iter(self): return 0
    def get_end_iter(self): return 0
class TextView(Widget):
    def __init__(self, *a, **kw):
        super().__init__(); self.buf = Buffer()
    def get_buffer(self): return self.buf


class Dialog(Widget):
    OPENED = []
    def __init__(self, *a, **kw):
        super().__init__(); self.area = Box(); self.add(self.area)
        self.kw = kw; Dialog.OPENED.append(self)
    def get_content_area(self): return self.area
    def run(self):
        r = RESPONSES.pop(0) if RESPONSES else "cancel"
        return r(self) if callable(r) else r
    def get_filename(self): return self._chosen
    _chosen = None
    def set_current_folder(self, f): pass
class MessageDialog(Dialog): pass
class FileChooserDialog(Dialog): pass
class FontChooserDialog(Dialog):
    def get_font(self): return "Sans 12"
class Settings(Any):
    @staticmethod
    def get_default(): return Any()
class FileFilter(Widget): pass
class CssProvider(Widget):
    def load_from_data(self, d): pass


class _Ns:
    def __init__(self, **kw): self.__dict__.update(kw)
    def __getattr__(self, n):
        if n.startswith("__"): raise AttributeError(n)
        v = Any(); setattr(self, n, v); return v


Gtk = _Ns(**{k: v for k, v in globals().items() if isinstance(v, type)})
Gtk.ResponseType = _Ns(OK="ok", CANCEL="cancel", YES="yes", NO="no",
                       REJECT="reject", CLOSE="close")
Gtk.main = Gtk.main_quit = lambda *a: None
Gtk.events_pending = lambda: False
Gdk = _Ns(RGBA=RGBA)
GLib = _Ns(idle_add=lambda f, *a: IDLE.append((f, a)) or 1,
           timeout_add=lambda ms, f, *a: TIMERS.append((f, a)) or 1,
           source_remove=lambda i: None, get_user_name=lambda: "tester",
           get_real_name=lambda: "Tester", markup_escape_text=lambda s: s)
Pango, PangoCairo, GdkPixbuf, Gio, GObject = (Any() for _ in range(5))
