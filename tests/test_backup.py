import os, sys, tempfile, unittest, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import gdmui_backup as bk


class Backup(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.z = os.path.join(self.d, "e.zip")

    def put(self, name, data=b"x"):
        p = os.path.join(self.d, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
        return p

    def test_round_trip(self):
        bg = self.put("pic.JPG", b"picture")
        self.put("me/background.conf", b"[background]")
        self.put("me/still.jpg", b"s")
        self.put("me/secret", b"no")
        missing = bk.write(self.z, {"dim": "0.50", "old_key": "1"},
                           '{"version": 1, "elements": {}}', "dark",
                           {"background": bg, "anim_custom": "/nope.py"},
                           os.path.join(self.d, "me"))
        self.assertEqual(missing, ["/nope.py"])
        c = bk.read(self.z)
        self.assertEqual(c["settings"], {"dim": "0.50", "old_key": "1"})
        self.assertEqual(sorted(c["user"]), ["background.conf", "still.jpg"])
        paths, stage = bk.unpack(c, os.path.join(self.d, "out"))
        with open(paths["background"], "rb") as f:
            self.assertEqual(f.read(), b"picture")
        self.assertTrue(os.path.isfile(os.path.join(stage, "still.jpg")))

    def test_changed(self):
        self.assertEqual(bk.changed({"a": "1", "b": "2", "old": "3"},
                                    {"a": "1", "b": "9"}),
                         {"b": "2", "old": "3"})
        self.assertEqual(bk.as_text(0.3, 0.3), "0.30")

    def test_unsafe_and_broken_files(self):
        with zipfile.ZipFile(self.z, "w") as z:
            z.writestr("data.json",
                       '{"format": 1, "settings": {}, "style": {}}')
            z.writestr("../evil", "x")
            z.writestr("user/../../evil", "x")
            z.writestr("files/../x.py", "x")
        c = bk.read(self.z)
        self.assertEqual((c["files"], c["user"]), ({}, {}))
        with self.assertRaises(ValueError):
            bk.read(self.put("bad.zip", b"not a zip"))


if __name__ == "__main__":
    unittest.main()
