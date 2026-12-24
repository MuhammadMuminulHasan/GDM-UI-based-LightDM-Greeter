import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from gdmui_pam import is_anchor


class Anchor(unittest.TestCase):
    def test_distributions(self):
        for line in ("@include common-auth", "auth include system-login",
                     "auth       substack     password-auth",
                     "auth substack system-auth", "auth include common-auth"):
            self.assertTrue(is_anchor(line), line)

    def test_other_lines(self):
        for line in ("account include system-login", "auth required pam_env.so",
                     "auth include postlogin", "# auth include system-auth"):
            self.assertFalse(is_anchor(line), line)


if __name__ == "__main__":
    unittest.main()
