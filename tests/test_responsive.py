"""Folding of the responsive top panel (stand-in widgets)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import gdmui_responsive as r  # noqa: E402


class W:
    def __init__(self, width=0, visible=True):
        self.width, self.visible, self.parent = width, visible, None

    def get_parent(self):
        return self.parent

    def get_visible(self):
        return self.visible

    def show(self):
        self.visible = True


class Box:
    def __init__(self):
        self.kids = []

    def pack_start(self, w, *a):
        assert w.parent is None
        w.parent = self
        self.kids.append(w)

    pack_end = pack_start

    def remove(self, w):
        self.kids.remove(w)
        w.parent = None

    def get_preferred_width(self):
        n = sum(k.width for k in self.kids if k.visible)
        return n, n


class Fit(unittest.TestCase):
    def setUp(self):
        self.boxes = {a: Box() for a in ("left", "center", "right")}
        self.clock, self.wifi, self.power = W(100), W(150), W(30)
        self.short = []
        self.drawer, self.more = Box(), W(30, False)
        self.f = r.Fitter(
            self.boxes, [(self.clock, "center", False),
                         (self.power, "right", False),
                         (self.wifi, "right", True)],
            self.drawer, self.more,
            lambda s: self.short.append(s), [], None)

    def test_fold_and_come_back(self):
        self.assertEqual(self.f.fit(800), r.FULL)
        self.assertEqual(self.f.fit(300), r.FOLDED)
        self.assertEqual(self.drawer.kids, [self.wifi])
        self.assertEqual(self.boxes["right"].kids, [self.power, self.more])
        self.assertEqual(self.f.fit(800), r.FULL)
        self.assertEqual(self.boxes["right"].kids, [self.power, self.wifi])
        self.assertEqual(self.drawer.kids, [])
        self.assertIsNone(self.more.parent)

    def test_hidden_item_needs_no_button(self):
        self.wifi.visible = False
        self.f.fit(100)
        self.assertIsNone(self.more.parent)

    def test_short_clock(self):
        self.assertEqual(r.short_format("%a %d %b  %H:%M"), "%H:%M")
        self.assertEqual(r.short_format("%a %I:%M %p"), "%I:%M %p")


if __name__ == "__main__":
    unittest.main()
