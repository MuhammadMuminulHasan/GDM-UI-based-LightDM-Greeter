import os, re, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def rd(p):
    return open(os.path.join(ROOT, p)).read()

class LightBackground(unittest.TestCase):
    def test_key_everywhere(self):
        for f in ("src/gdm-ui-greeter", "src/gdm-ui-greeter-settings"):
            self.assertIn('"background_light"', rd(f), f)
        a = rd("src/gdm-ui-greeter-apply")
        self.assertGreaterEqual(a.count('"background_light"'), 3)

    def test_assets_shipped(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "assets/default-forest-day.jpg")))
        self.assertIn("default-forest-day.jpg", rd("install.sh"))

    def test_defaults_point_to_day(self):
        for f in ("src/gdm-ui-greeter", "src/gdm-ui-greeter-settings"):
            self.assertRegex(rd(f), r'"background_light": "[^"]*default-forest-day\.jpg"')

if __name__ == "__main__":
    unittest.main()
