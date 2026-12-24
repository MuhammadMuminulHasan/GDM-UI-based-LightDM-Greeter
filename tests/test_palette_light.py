#  light theme (dark text): the extracted colours must keep their colour
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import gdmuicommon as c


def forest():
    px = []
    for i in range(1024):
        t = (i % 32) / 31.0
        px.append((int(40 + 50 * t), int(80 + 60 * t), int(30 + 20 * t)))   # greens, dark to mid
    return px


class Light(unittest.TestCase):
    def test_dark_text_keeps_colour(self):
        p = c.make_palette(forest(), False, (255, 255, 255), 0.35, None, ((255, 255, 255), 0.4))
        for k in ("c2", "c3"):
            L, C, h = c.to_oklch(c._hex_rgb(p[k]))
            self.assertGreater(L, 0.28, k)       # not black
            self.assertGreater(C, 0.04, k)       # still green
        self.assertGreaterEqual(p["contrast2"], 4.4)
        self.assertGreaterEqual(p["contrast1"], 5.9)
        self.assertLessEqual(p["dim_used"], c.AUTO_DIM_MAX_LIGHT + 1e-9)

    def test_light_text_unchanged_range(self):
        p = c.make_palette(forest(), True, (0, 0, 0), 0.35, None, ((0, 0, 0), 0.4))
        self.assertLessEqual(p["dim_used"], c.AUTO_DIM_MAX + 1e-9)


if __name__ == "__main__":
    unittest.main()
