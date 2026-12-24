import os, subprocess, sys, tempfile, unittest


class T(unittest.TestCase):
    def test_settings_window_builds(self):
        script = os.path.join(os.path.dirname(__file__), "settings_smoke.py")
        with tempfile.TemporaryDirectory() as home:
            r = subprocess.run([sys.executable, script], env=dict(os.environ, HOME=home),
                               capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("BUILT", r.stdout)
        self.assertIn("'About'", r.stdout)
        self.assertIn("'Maintenance'", r.stdout)
