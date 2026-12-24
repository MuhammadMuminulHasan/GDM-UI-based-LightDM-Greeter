"""The top panel preview never overlaps."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import gdmui_panelview as pv  # noqa: E402


class Layout(unittest.TestCase):
    def test_no_overlap_at_any_width(self):
        rnd = random.Random(1)
        for _ in range(3000):
            n = rnd.randint(1, 16)
            items = [(rnd.choice(list(pv.COLOURS)),
                      rnd.choice(("left", "right"))) for _ in range(n)]
            if rnd.random() < 0.7:
                items[0] = (items[0][0], "center")
            width = rnd.randint(150, 1400)
            boxes, _s = pv.layout(items, [rnd.randint(50, 220)] * n, width)
            spans = sorted((x, x + w) for x, w, _n in boxes)
            self.assertGreaterEqual(spans[0][0], pv.EDGE - 0.01)
            self.assertLessEqual(spans[-1][1], width - pv.EDGE + 0.01)
            for a, b in zip(spans, spans[1:]):
                self.assertLessEqual(a[1], b[0] + 0.01)

    def test_names_give_way_to_symbols(self):
        items = [("hostname", "left"), ("clock", "center"),
                 ("power", "right")]
        self.assertEqual([b[2] for b in pv.layout(items, [120] * 3, 900)[0]],
                         [True, True, True])
        self.assertEqual([b[2] for b in pv.layout(items, [120] * 3, 220)[0]],
                         [False, True, False])

    def test_hit_and_empty(self):
        self.assertEqual(pv.layout([], [], 300)[0], [])
        boxes = pv.layout([("wifi", "left")], [80], 300)[0]
        self.assertEqual(pv.hit(boxes, 20), 0)
        self.assertIsNone(pv.hit(boxes, 290))


if __name__ == "__main__":
    unittest.main()
