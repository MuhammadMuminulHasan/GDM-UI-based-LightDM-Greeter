"""The optional "responsive" top panel of the login screen, much
like a phone's: when the items do not fit, first the clock gets shorter and
long names are cut with "...", then Wi-Fi, sound, accessibility, keyboard
layout and desktop move behind one quick-settings button. The clock and the
power button always stay. The widgets are moved, never made anew, so they
keep working. No GTK import: the greeter hands the widgets in."""

FULL, SHORT, FOLDED = 0, 1, 2


def short_format(fmt):
    """The same clock without the day and date."""
    return "%I:%M %p" if "%I" in fmt else "%H:%M"


class Fitter:
    def __init__(self, boxes, parts, drawer, more, clock, labels, ellipsize):
        """boxes: {align: box}. parts: [(widget, align, foldable)] in the
        order they were packed. clock(short), ellipsize(label, on)."""
        self.boxes, self.parts = boxes, parts
        self.drawer, self.more = drawer, more
        self.clock, self.labels, self.ellipsize = clock, labels, ellipsize
        self.level, self.seen = FULL, None

    def apply(self, level):
        self.clock(level >= SHORT)
        for label in self.labels:
            self.ellipsize(label, level >= SHORT)
        for w in [p[0] for p in self.parts] + [self.more]:
            parent = w.get_parent()
            if parent is not None:
                parent.remove(w)
        folded = False
        for w, align, foldable in self.parts:
            if level == FOLDED and foldable:
                self.drawer.pack_start(w, False, False, 0)
                folded = folded or w.get_visible()
            elif align == "right":
                self.boxes[align].pack_end(w, False, False, 0)
            else:
                self.boxes[align].pack_start(w, False, False, 0)
        if folded:
            self.boxes["right"].pack_end(self.more, False, False, 0)
            self.more.show()
        self.level = level

    def need(self):
        """Width the panel wants now. The centre stays in the middle, so it
        needs the wider side twice."""
        left, mid, right = (self.boxes[a].get_preferred_width()[1]
                            for a in ("left", "center", "right"))
        if any(a == "center" for _w, a, _f in self.parts):
            return mid + 2 * max(left, right) + 16
        return left + right + 16

    def fit(self, width):
        """Call now and then; it only works when something has changed."""
        now = (width,) + tuple(
            (w.get_visible(), len(w.get_text()) if hasattr(w, "get_text")
             else len(w.get_label() or "") if hasattr(w, "get_label") else 0)
            for w, _a, _f in self.parts)
        if now == self.seen:
            return self.level
        self.seen = now
        for level in (FULL, SHORT, FOLDED):
            self.apply(level)
            if self.need() <= width:
                break
        return self.level
