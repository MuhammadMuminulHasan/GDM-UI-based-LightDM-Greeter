#  camera detection with a made-up /sys/class/video4linux
import os, tempfile, unittest
import gdmui_face as f


def make(root, items):
    for n, (name, index) in items.items():
        d = os.path.join(root, n)
        os.makedirs(d)
        open(os.path.join(d, "name"), "w").write(name + "\n")
        open(os.path.join(d, "index"), "w").write(str(index) + "\n")


class Face(unittest.TestCase):
    def test_kinds(self):
        with tempfile.TemporaryDirectory() as t:
            make(t, {"video0": ("Integrated Camera", 0), "video1": ("Integrated Camera", 1),
                     "video2": ("Integrated IR Camera", 0), "video3": ("Plain Cam", 0)})
            fm = {"/dev/video0": {"MJPG", "YUYV"}, "/dev/video2": {"GREY"},
                  "/dev/video3": {"GREY", "YUYV"}}
            cams = f.list_cameras(t, "/dev", lambda p: fm.get(p))
            self.assertEqual([(c["path"], c["kind"]) for c in cams],
                             [("/dev/video0", "rgb"), ("/dev/video2", "ir"),
                              ("/dev/video3", "rgb")])
            self.assertEqual(f.summary(cams), (True, True))

    def test_name_only_when_no_v4l2_ctl(self):
        with tempfile.TemporaryDirectory() as t:
            make(t, {"video0": ("HD WebCam", 0), "video1": ("Windows Hello Camera", 0)})
            cams = f.list_cameras(t, "/dev", lambda p: None)
            self.assertEqual([c["kind"] for c in cams], ["rgb", "ir"])

    def test_none(self):
        self.assertEqual(f.list_cameras("/nonexistent"), [])
        self.assertEqual(f.summary([]), (False, False))

    def test_no_capture_node_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            make(t, {"video0": ("Cam", 0)})
            self.assertEqual(f.list_cameras(t, "/dev", lambda p: set()), [])


if __name__ == "__main__":
    unittest.main()
