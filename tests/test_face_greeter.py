"""The greeter's face logic, run without GTK: the real method
sources are taken from src/gdm-ui-greeter and called on a stand-in object."""
import ast, os, re, textwrap, types, unittest
from unittest import mock

SRC = os.path.join(os.path.dirname(__file__), "..", "src", "gdm-ui-greeter")


def methods(*names):
    text = open(SRC, encoding="utf-8").read()
    cls = next(n for n in ast.parse(text).body
               if isinstance(n, ast.ClassDef) and n.name == "Greeter")
    ns = {"_": str, "re": re, "DEMO": False,
          "LightDM": mock.MagicMock()}
    for f in cls.body:
        if isinstance(f, ast.FunctionDef) and f.name in names:
            exec(textwrap.dedent("    " + ast.get_source_segment(text, f)), ns)
    return ns


class T(unittest.TestCase):
    def setUp(self):
        self.ns = methods("write_choice", "on_prompt", "on_enter")
        self.g = mock.MagicMock()
        self.g.cur_user, self.g.manual, self.g.mode = "ann", False, "face"
        self.g.page, self.g.prompt_pending = "login", False
        self.g._pending_pw, self.g._face_running = None, False

    def written(self):
        m = mock.mock_open()
        self.ns["open"] = m
        self.ns["write_choice"](self.g)
        return m().write.call_args[0][0]

    def test_camera_only_on_the_login_page(self):
        self.g.page = "lock"
        self.assertEqual(self.written(), "password")
        self.assertFalse(self.g._face_running)
        self.g.page = "login"
        self.assertEqual(self.written(), "face")
        self.assertTrue(self.g._face_running)

    def secret(self):
        p = self.ns["LightDM"].PromptType.SECRET
        self.g._msg_custom = False
        self.ns["on_prompt"](self.g, self.g.greeter, "Password:", p)

    def test_failed_face_falls_back_to_password(self):
        self.g._face_running = True
        self.secret()
        self.g.apply_mode.assert_called_with("password")
        self.assertEqual(self.g._face_skip, "ann")
        self.g.greeter.respond.assert_not_called()

    def test_password_typed_during_the_check_is_sent(self):
        self.g._face_running = True
        self.g.entry.get_text.return_value = "secret"
        self.ns["on_enter"](self.g)
        self.g.greeter.respond.assert_not_called()
        self.secret()
        self.g.greeter.respond.assert_called_once_with("secret")

    def test_prompt_without_a_face_check_is_not_a_failure(self):
        self.secret()
        self.g.apply_mode.assert_not_called()


class Drawing(unittest.TestCase):
    def test_every_state_draws(self):
        import math
        path = os.path.join(os.path.dirname(SRC), "gdmuicommon.py")
        text = open(path, encoding="utf-8").read()
        f = next(n for n in ast.parse(text).body
                 if isinstance(n, ast.FunctionDef) and n.name == "draw_face")
        ns = {"math": math}
        exec(ast.get_source_segment(text, f), ns)
        for state in ("idle", "scan", "ok", "fail"):
            for shape in ("round", "box"):
                cr = mock.MagicMock()
                ns["draw_face"](cr, 96, 96, state, 0.1, shape)
                self.assertTrue(cr.stroke.called)


if __name__ == "__main__":
    unittest.main()
