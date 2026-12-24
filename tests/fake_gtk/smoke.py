"""Runs the settings app against a stand-in GTK (no GTK needed):
    python3 -B tests/fake_gtk/smoke.py src
It checks behaviour only. It can NOT find wrong GTK calls or layout faults."""
import configparser, importlib.machinery, importlib.util, os, sys, tempfile, traceback
SRC = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), SRC]
tmp = tempfile.mkdtemp()
os.environ["XDG_DATA_HOME"] = tmp
from gi.repository import Gtk, IDLE, RESPONSES, Dialog
import gdmuicommon as common
from gu_style import forms
import gdmui_stylepages as sp

loader = importlib.machinery.SourceFileLoader("st", SRC + "/gdm-ui-greeter-settings")
st = importlib.util.module_from_spec(importlib.util.spec_from_loader("st", loader))
loader.exec_module(st)
st.CONF = os.path.join(tmp, "greeter.conf")

FAILS = []
def check(name, cond, extra=""):
    if not cond:
        FAILS.append(name); print("FAIL", name, extra)

def run_idle():
    while IDLE:
        f, a = IDLE.pop(0); f(*a)

def walk(w):
    yield w
    for c in w.get_children():
        yield from walk(c)

win = st.Settings(); run_idle()
check("elements tab built", getattr(win, "elements_page", None) is not None)
check("nothing unsaved at start", win.unsaved_count() == 0, win.unsaved_count())
win.elements_page.refresh()

# every element pencil: open + OK without touching anything = no change
for eid in forms.LOGIN:
    before = win.style_state.text(); conf = win.collect()
    RESPONSES[:] = ["ok"]
    try:
        win.elements_page.pencil(None, eid)
    except Exception:
        traceback.print_exc(); check("pencil " + eid, False)
    check("pencil noop style " + eid, win.style_state.text() == before)
    check("pencil noop conf " + eid, win.collect() == conf)

# add an animation with one change, tick position and colours, then OK
def fill(dlg):
    def press(label):
        for b in [w for w in walk(dlg) if isinstance(w, Gtk.Button) and w.get_label() == label]:
            b.click()
    press("Add animation"); press("Add change")
    for key, (tick, _get) in dlg.getters.items():
        if key == "position" or key.startswith(("color", "bg_color")):
            tick.set_active(True)
    return "ok"
for eid in forms.LOGIN:
    errs = []
    def second(dlg):
        errs.append(dlg.error.get_text()); return "cancel"
    RESPONSES[:] = [fill, second]
    try:
        win.elements_page.pencil(None, eid)
    except Exception:
        traceback.print_exc(); check("anim " + eid, False)
    check("anim/position accepted " + eid, not errs, errs)
    RESPONSES[:] = ["ok"]; before = win.style_state.text()
    win.elements_page.pencil(None, eid)
    check("reopen keeps " + eid, win.style_state.text() == before,
          (before[:150], win.style_state.text()[:150]))
    RESPONSES[:] = ["reject"]; win.elements_page.pencil(None, eid)
    check("reset this " + eid, eid not in win.style_state.store.data["elements"])

# every welcome item type, every pencil row
for kind in common.ITEM_TYPES:
    if not any(i["type"] == kind for i in win.items):
        win.on_add_item(None, kind)
for idx in range(len(win.items)):
    for flag in (True, False):
        it = win.items[idx]
        for k in ("show_date", "show_status", "source"):
            if k in it: it[k] = flag
        try:
            win.build_props(idx); run_idle()
            pens = [w for w in walk(win.prop_holder)
                    if any(c[0] == win.welcome_pencil for c in w._sig.get("clicked", ()))]
            check("has pencils %s %s" % (it["type"], flag), pens or not flag and it["type"] == "statusbar")
            for p in pens:
                before = dict(win.items[idx]); sbefore = win.style_state.text()
                RESPONSES[:] = ["ok"]; p.click(); run_idle()
                check("welcome pencil noop item " + it["type"], win.items[idx] == before,
                      (before, win.items[idx]))
                check("welcome pencil noop style " + it["type"], win.style_state.text() == sbefore)
        except Exception:
            traceback.print_exc(); check("welcome " + it["type"], False)

# cancel
win.on_reset(None); win.load(); win.saved_conf = win.collect()
ref = win.collect()
win.w["avatar_size"][1](200); win.w["welcome_text"][1]("x")
check("unsaved counted", win.unsaved_count() == 2, win.unsaved_count())
RESPONSES[:] = ["ok"]; win.on_cancel()
check("cancel restores", win.collect() == ref)

# leaving a quick box without typing: no error, no change
for radius_key in ("entry_radius", "user_row_radius", "user_row_width"):
    win.load(); win.w[radius_key][1](0); win.elements_page.refresh()
    for (eid, prop), w in win.elements_page.quicks.items():
        if forms.OLD_KEYS.get((eid, prop)) == radius_key:
            conf = win.collect()
            w.emit("focus-out-event", None)
            text = win.elements_page.rows[eid].get_text()
            check("quick focus-out " + radius_key, "number" not in text.lower(), text)
            check("quick focus-out keeps " + radius_key, win.collect() == conf)
    for eid in forms.LOGIN:
        if any(e == eid and o == radius_key for (e, _k), o in forms.OLD_KEYS.items()):
            conf = win.collect(); RESPONSES[:] = ["ok"]
            win.elements_page.pencil(None, eid)
            check("pencil ok at 0 " + radius_key, win.collect() == conf)

# reset all element looks also resets the sizes shown in those rows
win.load(); win.w["avatar_size"][1](300)
win.style_state.store.set("user_name", "font_size", 30)
RESPONSES[:] = ["ok"]; win.elements_page.reset_all()
check("reset all: looks", not win.style_state.store.data["elements"])
check("reset all: sizes", win.collect()["avatar_size"] == "180", win.collect()["avatar_size"])

# export / import round trip
win.load(); win.saved_conf = win.collect()
exp = os.path.join(tmp, "a.zip")
win.export_to(exp)
import gdmui_backup as bk
got = bk.read(exp)["settings"]
if not os.path.exists(st.DEFAULTS["background"]):   # package not installed
    got.pop("background", None)
check("untouched export is empty", not got, got)
win.w["avatar_size"][1](220); win.w["user_row_radius"][1](0)
win.items[0]["size"] = 77; win.refresh_list(0); win.w["panel_height"][1](40)
win.style_state.store.set("user_name", "color", "#112233")
want, wstyle = win.collect(), win.style_state.text()
win.export_to(exp)
win.on_reset(None); win.style_state.store.reset()
RESPONSES[:] = ["cancel"]; win.import_from(exp)
diff = {k: (want[k], v) for k, v in win.collect().items() if v != want[k]}
check("import restores settings", not diff, diff)
check("import restores looks", win.style_state.text() == wstyle)

# an export made right after "Reset to defaults" restores those values
win.on_reset(None); want = win.collect(); win.export_to(exp)
win.load(); RESPONSES[:] = ["cancel"]; win.import_from(exp)
diff = {k: (want[k][:120], v[:120]) for k, v in win.collect().items() if v != want[k]}
check("import after reset", not diff, diff)

# search: every result can be opened
win.load()
entries = win.search_entries()
check("search has entries", len(entries) > 100, len(entries))
for text, page, tab, target in entries:
    try:
        win.go_to(*target); run_idle()
    except Exception:
        traceback.print_exc(); check("go_to " + text, False); break

for f in (win.side_state, win.show_unsaved, win.build_window_page and win.refresh_report):
    try:
        f()
    except Exception:
        traceback.print_exc(); check(f.__name__, False)
import gdmui_sidepreview as side
for view in ("welcome", "login"):
    side.layout(win.collect(), win.style_state.store.data["elements"], view, "T")
print("FAILED %d" % len(FAILS))
