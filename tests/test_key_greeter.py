"""The greeter's security key logic, run without GTK."""
import os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from test_face_greeter import methods


class T(unittest.TestCase):
    def setUp(self):
        self.ns = methods("write_choice", "on_prompt", "on_enter", "on_message")
        self.g = mock.MagicMock()
        self.g.cur_user, self.g.manual, self.g.mode = "ann", False, "key"
        self.g.page, self.g.prompt_pending = "login", False
        self.g._pending_pw, self.g._key_running = None, False
        self.g._face_running = False

    def test_key_only_waits_on_the_login_page(self):
        for page, want in (("lock", "password"), ("login", "key")):
            self.g.page = page
            m = mock.mock_open()
            self.ns["open"] = m
            self.ns["write_choice"](self.g)
            self.assertEqual(m().write.call_args[0][0], want)
            self.assertEqual(self.g._key_running, want == "key")

    def test_password_prompt_means_no_key(self):
        self.g._key_running, self.g._msg_custom = True, False
        self.ns["on_prompt"](self.g, self.g.greeter, "Password:",
                             self.ns["LightDM"].PromptType.SECRET)
        self.g.apply_mode.assert_called_with("password")
        self.assertEqual(self.g._key_skip, "ann")
        self.g.greeter.respond.assert_not_called()

    def test_typed_password_cancels_the_wait(self):
        self.g.cfg = {"keep_pw_box": True}
        self.g.entry.get_text.return_value = "secret"
        self.ns["on_enter"](self.g)
        self.assertEqual(self.g._pending_pw, "secret")
        self.g.restart_auth.assert_called_once_with()

    def test_cue_asks_for_a_touch(self):
        self.g._key_running = True
        self.ns["on_message"](self.g, self.g.greeter, "Please touch the device.",
                              self.ns["LightDM"].MessageType.INFO)
        self.assertEqual(self.g.fp_event.call_args[0][0], "scan")


if __name__ == "__main__":
    unittest.main()
