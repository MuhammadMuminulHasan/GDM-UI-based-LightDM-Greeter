#  face helper + matcher with PICTURES (no camera).
# Needs: python with face_recognition (dlib), numpy, opencv; FACE_TEST_IMAGES =
# a folder with obama.jpg obama2.jpg biden.jpg (not shipped: public test photos
# from the face_recognition project's tests/test_images). Otherwise skipped.
import importlib.machinery, importlib.util, io, json, os, sys, tempfile, unittest

IMG = os.environ.get("FACE_TEST_IMAGES", "")
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)
try:
    import gdmui_facematch as fm
    HAVE = fm.engine_status()["ok"] and os.path.isfile(os.path.join(IMG, "obama.jpg"))
except Exception:
    HAVE = False


def load_helper(tmp):
    ld = importlib.machinery.SourceFileLoader("facehelper", os.path.join(SRC, "gdm-ui-greeter-face"))
    h = importlib.util.module_from_spec(importlib.util.spec_from_loader("facehelper", ld))
    ld.exec_module(h)
    h.BASE = tmp; h.DATA = tmp + "/face"; h.OK = tmp + "/face-ok"; h.HAS = tmp + "/face-has"
    h.CH = tmp + "/choice"; h.FAILS = tmp + "/face.fails"; h.PAM = tmp + "/pam-lightdm"
    return h


def pic(name):
    import face_recognition
    return face_recognition.load_image_file(os.path.join(IMG, name))


@unittest.skipUnless(HAVE, "face_recognition or test pictures missing")
class Face(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.h = load_helper(self.t)
        open(self.h.PAM, "w").write("auth required pam_x.so\n@include common-auth\n")
        fm.camera_frames = lambda path, kind, seconds: iter(self.frames)

    def run_h(self, fn, *a, stdin=""):
        sys.stdin = io.StringIO(stdin)
        try:
            fn(*a)
            return 0
        except SystemExit as e:
            return e.code
        finally:
            sys.stdin = sys.__stdin__

    def enroll(self):
        self.frames = [pic("obama.jpg")] * 12
        fm_enroll = fm.enroll
        fm.enroll = lambda fr, shots, prog, **k: fm_enroll(fr, shots, prog, min_gap=0)
        try:
            return self.run_h(self.h.cmd_enroll, "nobody", "rgb", "/dev/video0", stdin="commit\n")
        finally:
            fm.enroll = fm_enroll

    def test_enroll_then_verify(self):
        self.assertEqual(self.enroll(), 0)
        d = self.h.load("nobody")
        self.assertEqual(len(d["encodings"]), 5)
        self.assertEqual(oct(os.stat(self.t + "/face/nobody.json").st_mode & 0o777), "0o600")
        os.makedirs(self.h.OK); open(self.h.OK + "/nobody", "w").close()
        os.environ["PAM_USER"] = "nobody"
        self.frames = [pic("obama2.jpg")] * 3
        self.assertEqual(self.run_h(self.h.cmd_verify), 0)          # same person
        self.frames = [pic("biden.jpg")] * 3
        self.assertEqual(self.run_h(self.h.cmd_verify), 1)          # other person
        self.frames = []
        self.assertEqual(self.run_h(self.h.cmd_verify), 1)          # no camera / no frames

    def test_abort_saves_nothing(self):
        self.frames = [pic("obama.jpg")] * 12
        fm_enroll = fm.enroll
        fm.enroll = lambda fr, shots, prog, **k: fm_enroll(fr, shots, prog, min_gap=0)
        try:
            r = self.run_h(self.h.cmd_enroll, "nobody", "rgb", "/dev/video0", stdin="abort\n")
        finally:
            fm.enroll = fm_enroll
        self.assertNotEqual(r, 0)
        self.assertFalse(os.path.exists(self.t + "/face/nobody.json"))

    def test_bad_camera_and_no_face(self):
        self.assertNotEqual(self.run_h(self.h.cmd_enroll, "nobody", "rgb", "/etc/passwd"), 0)
        self.assertNotEqual(self.run_h(self.h.cmd_enroll, "root", "rgb", "/dev/video0"), 0)
        import numpy as np
        self.frames = [np.zeros((200, 200, 3), dtype="uint8")] * 5
        self.assertNotEqual(self.run_h(self.h.cmd_enroll, "nobody", "rgb", "/dev/video0", stdin="commit\n"), 0)

    def test_lockout_after_five_fails(self):
        self.enroll()
        os.makedirs(self.h.OK); open(self.h.OK + "/nobody", "w").close()
        os.environ["PAM_USER"] = "nobody"
        self.frames = [pic("biden.jpg")] * 3
        for _ in range(5):
            self.run_h(self.h.cmd_verify)
        self.frames = [pic("obama2.jpg")] * 3          # right face, but locked for a minute
        self.assertEqual(self.run_h(self.h.cmd_verify), 1)

    def test_gate_and_pam(self):
        os.makedirs(self.h.OK); os.makedirs(self.h.CH)
        open(self.h.OK + "/nobody", "w").close()
        os.environ["PAM_USER"] = "nobody"
        self.assertEqual(self.run_h(self.h.cmd_gate), 1)             # no choice yet
        open(self.h.CH + "/nobody", "w").write("fingerprint")
        self.assertEqual(self.run_h(self.h.cmd_gate), 1)
        open(self.h.CH + "/nobody", "w").write("face")
        self.assertEqual(self.run_h(self.h.cmd_gate), 0)
        self.h.pam(True)
        s = open(self.h.PAM).read()
        self.assertEqual(s.count("gdm-ui-greeter-face"), 4)           # path + tag on 2 lines
        self.assertLess(s.index("gdm-ui-greeter-face"), s.index("@include common-auth"))
        self.h.pam(False)
        self.assertEqual(open(self.h.PAM).read(), "auth required pam_x.so\n@include common-auth\n")

    def test_two_faces_refused(self):
        import numpy as np
        a, b = pic("obama.jpg"), pic("biden.jpg")
        h = min(a.shape[0], b.shape[0])
        both = np.hstack([a[:h], b[:h]])
        enc, why = fm.encode(both)
        self.assertIsNone(enc)
        self.assertEqual(why, "many_faces")


if __name__ == "__main__":
    unittest.main()
