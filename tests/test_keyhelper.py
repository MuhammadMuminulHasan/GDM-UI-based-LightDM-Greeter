import importlib.machinery, importlib.util, os, sys, tempfile, unittest

SRC = os.path.join(os.path.dirname(__file__), "..", "src", "gdm-ui-greeter-key")
loader = importlib.machinery.SourceFileLoader("keyhelper", SRC)
key = importlib.util.module_from_spec(importlib.util.spec_from_loader("keyhelper", loader))
loader.exec_module(key)


class KeyHelper(unittest.TestCase):
    PAM = ["auth required pam_env.so\n", "@include common-auth\n"]

    def test_pam_lines(self):
        on = key.pam_text(list(self.PAM), True)
        self.assertEqual(len(on), 4)
        self.assertIn(" gate ", on[1])
        self.assertIn("pam_u2f.so", on[2])
        self.assertNotIn("nouserok", "".join(on))
        self.assertIn("default=ignore", on[2])
        self.assertEqual(key.pam_text(on, False), self.PAM)
        self.assertEqual(key.pam_text(on, True), on)

    def test_does_not_split_another_method(self):
        other = ["auth [success=ok default=1] pam_exec.so x gate # gdm-ui-greeter-face\n",
                 "auth [success=done default=ignore] pam_exec.so x # gdm-ui-greeter-face\n",
                 "@include common-auth\n"]
        self.assertEqual(key.pam_text(other, True)[2:], other)

    def test_unsupported(self):
        with self.assertRaises(ValueError):
            key.pam_text(["auth required x\n"], True)

    def test_credential_lines(self):
        one = key.add_line("", "me:aa+/=,bb,es256,+presence\n", "me")
        self.assertEqual(one.count(":"), 1)
        self.assertEqual(key.add_line(one, ":cc,dd,es256,+presence", "me").count(":"), 2)
        for old, new in (("", "root:aa,bb"), ("", "me:aa\nroot:bb"), (one, "x:y"), ("", "")):
            with self.assertRaises(ValueError):
                key.add_line(old, new, "me")
        with self.assertRaises(ValueError):
            key.add_line("me" + ":a" * key.MAX_KEYS, ":b", "me")

    def test_locked_account(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("a:!$6$x:1::\nb:$6$y:1::\n")
        self.assertTrue(key.locked("a", f.name))
        self.assertFalse(key.locked("b", f.name))
        self.assertTrue(key.locked("b", "/nonexistent"))


if __name__ == "__main__":
    unittest.main()
