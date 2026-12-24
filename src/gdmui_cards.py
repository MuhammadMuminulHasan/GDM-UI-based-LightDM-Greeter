"""Turns the sections of a settings page into framed cards, in two
columns when the window is wide enough (one column below the other if not)."""
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib  # noqa: E402


def _groups(grid):
    """Children of the page grid, cut at each section heading."""
    rows = sorted(grid.get_children(), key=lambda w: (
        grid.child_get_property(w, "top-attach"),
        grid.child_get_property(w, "left-attach")))
    groups = [[]]
    for w in rows:
        if getattr(w, "card_start", False) and groups[-1]:
            groups.append([])
        groups[-1].append(w)
    return [g for g in groups if g]


def _card(grid, members):
    frame = Gtk.Frame()
    inner = Gtk.Grid(column_spacing=12, row_spacing=10)
    inner.set_border_width(12)
    top = min(grid.child_get_property(w, "top-attach") for w in members)
    for w in members:
        at = [grid.child_get_property(w, p) for p in
              ("left-attach", "top-attach", "width", "height")]
        grid.remove(w)
        if getattr(w, "card_start", False):
            w.set_margin_top(0)
        inner.attach(w, at[0], at[1] - top, at[2], at[3])
    frame.add(inner)
    frame.set_valign(Gtk.Align.START)
    frame.show()
    inner.show()
    return frame


def cardify(grid):
    groups = _groups(grid)
    if not groups:
        return
    cards = [_card(grid, g) for g in groups]
    tall = [c.get_preferred_height()[1] for c in cards]
    cut = min(range(1, len(cards) + 1),        # keep the reading order
              key=lambda k: max(sum(tall[:k]), sum(tall[k:])))
    row = Gtk.Box(spacing=12)
    row.set_hexpand(True)
    row.set_valign(Gtk.Align.START)
    columns = []
    for part in (cards[:cut], cards[cut:]):
        if not part:
            continue
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for card in part:
            column.pack_start(card, False, False, 0)
        column.set_hexpand(True)
        column.set_valign(Gtk.Align.START)
        column.show()
        row.pack_start(column, True, True, 0)
        columns.append(column)
    row.show()
    grid.attach(row, 0, 0, 2, 1)
    if len(columns) == 2:
        _follow(grid, row, columns)


def _follow(grid, row, columns):
    """Side by side or stacked, by the room the page has. The page's scroller
    must not pass the two-column width on to the window, or the window could
    never be made narrow again."""
    scroller = grid.get_parent()
    while not isinstance(scroller, Gtk.ScrolledWindow):
        scroller = scroller.get_parent()
    scroller.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.AUTOMATIC)
    row.set_orientation(Gtk.Orientation.VERTICAL)
    state = {"side": False}

    def least():
        return [c.get_preferred_width()[0] for c in columns]

    def turn():
        row.set_orientation(Gtk.Orientation.HORIZONTAL if state["side"]
                            else Gtk.Orientation.VERTICAL)
        return False

    def resized(_w, size):
        widths = least()
        scroller.set_min_content_width(max(widths) + 28)
        side = size.width >= sum(widths) + 40     # spacing and page border
        if side != state["side"]:
            state["side"] = side
            GLib.idle_add(turn)         # not while GTK is laying out

    scroller.set_min_content_width(max(least()) + 28)
    scroller.connect("size-allocate", resized)
