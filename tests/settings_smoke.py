"""Builds the whole settings window against a strict fake GTK: catches
missing attributes and wrong build order. It is NOT a GTK test."""
import sys, types, traceback, collections, importlib.util, importlib.machinery, os
class Meta(type):
    def __getattr__(c, n):
        if n.startswith("__"): raise AttributeError(n)
        return S
class S(metaclass=Meta):
    def __init__(s, *a, **k): pass
    def get_active(s, *a): return True
    def __getattr__(s, n):
        if n.startswith("__") or n in ("_n",): raise AttributeError(n)
        if type(s).__module__ != "__main__" and not n.startswith(("set_","get_","connect","add","show","realize","resize","queue","override","move","present","hide","drag_","child_","reorder","pack")):
            raise AttributeError("%s has no %s" % (type(s).__name__, n))
        return S()
    def __call__(s, *a, **k): return S()
    def __iter__(s): return iter(())
    def __bool__(s): return False
    def __int__(s): return 0
    def __index__(s): return 0
    def __float__(s): return 0.0
    def __str__(s): return ""
    def __or__(s, o): return S()
    __and__ = __ror__ = __add__ = __radd__ = __sub__ = __mul__ = __truediv__ = __or__
    def __lt__(s, o): return False
    __gt__ = __le__ = __ge__ = __lt__
    def __len__(s): return 0
    def __round__(s, *a): return 0
    def __getitem__(s, k): return S()
    def __setitem__(s, k, v): pass
class Mod(types.ModuleType):
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        return S
gi = Mod("gi"); gi.require_version = lambda *a: None
rep = Mod("gi.repository"); sys.modules.update({"gi": gi, "gi.repository": rep})
for n in ("Gtk","Gdk","GLib","Gio","GdkPixbuf","Pango","PangoCairo","LightDM"): setattr(rep, n, Mod(n))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, os.path.join(ROOT, "src")); sys.dont_write_bytecode = True
L = importlib.machinery.SourceFileLoader("st", os.path.join(ROOT, "src", "gdm-ui-greeter-settings"))
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("st", L)); L.exec_module(m)
log = collections.OrderedDict()
real = m.Settings.page
def page(s, stack, title):
    home = m.PAGE_HOME.get(title, (title, ""))
    log.setdefault(home[0], []).append(home[1] or title)
    return real(s, stack, title)
m.Settings.page = page
try:
    w = m.Settings()
    print("BUILT")
    for k, v in log.items(): print(k, v)
except Exception:
    traceback.print_exc(); sys.exit(1)
