import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import gdmui_distro as d


class Distro(unittest.TestCase):
    def test_every_family(self):
        for fam in d.SHOWN:
            for f in ("orca", "onboard", "fprintd", "u2f", "xephyr", "polkit"):
                self.assertTrue(d.shown(f, fam))

    def test_commands(self):
        self.assertEqual(d.argv("install", "orca", "alpine"), ["apk", "add", "orca"])
        self.assertEqual(d.argv("install", "u2f", "suse")[-1], "pam_u2f")
        self.assertIsNone(d.argv("install", "onboard", "nixos"))
        self.assertIn("app-accessibility/orca", d.shown("orca", "gentoo"))

    def test_extra_steps(self):
        self.assertIn("eselect repository enable gentoo-unity7",
                      d.shown("onboard", "gentoo"))
        self.assertIn("screenReader", d.shown("orca", "nixos"))
        self.assertIn("sbopkg is not installed",
                      d.note("orca", "slackware", which=lambda _t: None))
        self.assertEqual(d.note("orca", "arch"), "")

    def test_chosen_programs(self):
        have = lambda x: "/usr/bin/" + x
        self.assertEqual(d.program_argv("keyboard", "xvkbd", "", have)[:2], ["xvkbd", "-xtest"])
        self.assertEqual(d.program_argv("reader", "custom", "my-reader -a 'b c'", have),
                         ["my-reader", "-a", "b c"])
        for bad in ("", "x 'unclosed"):
            self.assertIsNone(d.program_argv("keyboard", "custom", bad, have))
        self.assertIsNone(d.program_argv("keyboard", "onboard", "", lambda x: None))
        self.assertEqual(d.names("matchbox", "gentoo"), ["x11-misc/matchbox-keyboard"])
        self.assertFalse(d.has_package("matchbox", "arch"))
        self.assertTrue(d.has_package("orca", "arch"))


if __name__ == "__main__":
    unittest.main()
