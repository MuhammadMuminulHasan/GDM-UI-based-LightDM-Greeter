import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import gdmui_search as s


class Search(unittest.TestCase):
    E = [("Avatar size", "Login screen", "Options", 1),
         ("Size", "Top panel", "", 2), ("Blur", "Background", "", 3)]

    def test_find(self):
        self.assertEqual([e[3] for e in s.find(self.E, "size")], [1, 2])
        self.assertEqual([e[3] for e in s.find(self.E, "panel size")], [2])
        self.assertEqual(s.find(self.E, "  "), [])

    def test_changes(self):
        a = '{"elements": {}}'
        b = '{"elements": {"avatar": {"props": {"width": 9}}}}'
        self.assertEqual(s.changes({"x": "1"}, {"x": "1"}, a, a), 0)
        self.assertEqual(s.changes({"x": "1"}, {"x": "2"}, a, b), 2)
        self.assertEqual(s.changes({}, {}, "{}", "{}"), 0)


if __name__ == "__main__":
    unittest.main()
