"""theme cycle and "any theme / per theme" backgrounds."""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import unittest

SRC = os.path.join(os.path.dirname(__file__), "..", "src")
sys.path.insert(0, SRC)
import gdmuicommon as common  # noqa: E402
import gdmui_backup as backup  # noqa: E402


def load_userstore():
    loader = importlib.machinery.SourceFileLoader(
        "userstore", os.path.join(SRC, "gdm-ui-greeter-userstore"))
    spec = importlib.util.spec_from_loader("userstore", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    mod.os.chown = lambda *a: None
    return mod


class Cycle(unittest.TestCase):
    def test_day_and_night(self):
        for now, want in ((359, "dark"), (360, "light"), (1079, "light"),
                          (1080, "dark"), (0, "dark")):
            self.assertEqual(common.theme_now("06:00", "18:00", now), want)

    def test_over_midnight_and_bad_times(self):
        self.assertEqual(common.theme_now("20:00", "04:00", 60), "light")
        self.assertEqual(common.theme_now("20:00", "04:00", 720), "dark")
        self.assertEqual(common.theme_now("x", "25:00", 720), "light")


class Store(unittest.TestCase):
    def setUp(self):
        self.u = load_userstore()
        self.d = tempfile.mkdtemp()

    def save(self, names, **kw):
        conf = dict(per_theme="true", slot="dark", mode="default",
                    light_mode="default", fit="fill", interval=30)
        conf.update(kw)
        self.u.save_bg(self.d, {n: b"x" for n in names}, conf, False)
        return sorted(os.listdir(self.d))

    def test_slots_are_independent(self):
        self.save(["still.jpg"], mode="still")
        got = self.save(["light-still.jpg"], slot="light", light_mode="still")
        self.assertEqual(got, ["background.conf", "light-still.jpg",
                               "still.jpg"])
        got = self.save([], mode="default")
        self.assertEqual(got, ["background.conf", "light-still.jpg"])
        self.assertEqual(self.u.read_conf(self.d)["light_mode"], "still")

    def test_change_settings_without_new_pictures(self):
        self.save(["still.jpg"], mode="still")
        self.save([], mode="still", per_theme="false")
        self.assertEqual(self.u.read_conf(self.d)["per_theme"], "false")
        self.assertIn("still.jpg", os.listdir(self.d))

    def test_missing_pictures_and_any_default(self):
        with self.assertRaises(SystemExit):
            self.save([], mode="still")
        self.save(["still.jpg"], mode="still")
        self.assertEqual(self.save([], per_theme="false", mode="default"), [])


class Export(unittest.TestCase):
    def test_light_pictures_are_exported(self):
        d = tempfile.mkdtemp()
        pic = os.path.join(d, "light-still.jpg")
        open(pic, "wb").write(b"x")
        out = os.path.join(tempfile.mkdtemp(), "e.zip")
        backup.write(out, {}, "{}", "system", {"background_light": pic}, d)
        got = backup.read(out)
        self.assertIn("background_light", got["files"])
        self.assertIn("light-still.jpg", got["user"])


if __name__ == "__main__":
    unittest.main()
