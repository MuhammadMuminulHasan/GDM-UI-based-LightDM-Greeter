import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import gdmuicommon as common
import gdmui_sidepreview as side


class Sketch(unittest.TestCase):
    def cfg(self, **more):
        items = [common.new_item(k) for k in common.ITEM_TYPES]
        return dict({"welcome_items": common.dump_items(items),
                     "lock_screen": "true", "welcome_text_show": "true",
                     "welcome_text": "Hi"}, **more)

    def test_everything_stays_on_the_screen(self):
        for view in ("welcome", "login"):
            for s in side.layout(self.cfg(), {}, view, "User"):
                self.assertTrue(0 <= s[1] <= side.W and 0 <= s[2] <= side.H, s)

    def test_login_follows_looks(self):
        looks = {"password_box": {"props": {"width": 400}}}
        shapes = side.layout(self.cfg(), looks, "login", "User")
        self.assertIn(400, [s[3] for s in shapes if s[0] == "rect"])

    def test_bad_values(self):
        side.layout({"welcome_items": "x", "lock_screen": "true",
                     "panel_height": "?"}, {}, "welcome", "")


if __name__ == "__main__":
    unittest.main()
