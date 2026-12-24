import json, os, tempfile, unittest
from gu_style import engine
from gu_style.engine import clean
from gu_style import ELEMENTS, Element, Invalid, Store, register, generate, frame, welcome_item


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.s = Store(os.path.join(self.d, "s.json"))

    def css(self, **kw):
        return generate(self.s.data, **kw)["css"]

    def test_untouched_gives_nothing(self):
        self.assertEqual(self.css(), "")

    def test_css_and_states(self):
        self.s.set("user_row", "color.hover", "#FF0000")
        self.s.set("user_row", "padding", [1, 2])
        self.assertIn(".gu-user-row:hover label { color: #ff0000; }", self.css())
        self.assertIn(".gu-user-row { padding: 1px 2px; }", self.css())

    def test_palette(self):
        self.s.set("user_name", "color", "palette:2")
        self.assertEqual(self.css(), "")
        self.assertIn("#222222", self.css(palette=["#111111", "#222222"]))

    def test_drawn_and_position(self):
        self.s.set("avatar", "width", 200)
        self.s.set("avatar", "position", {"x": 50, "y": 30})
        g = generate(self.s.data)
        self.assertEqual(g["drawn"]["avatar"], {"width": 200})
        self.assertEqual(g["layout"]["avatar"]["anchor"], "center")

    def test_rejects(self):
        for eid, key, v in (("user_name", "font_family", 'a"; } *{'),
                            ("user_name", "color", "red;"),
                            ("password_box", "height", 2),
                            ("password_box", "position", {"x": 0, "y": 50}),
                            ("password_box", "color", "#ffffff00"),
                            ("panel", "font_size", 20)):
            with self.assertRaises(Invalid, msg=(eid, key, v)):
                self.s.set(eid, key, v)

    def test_animation_rules(self):
        fade = {"prop": "opacity", "from": 0, "to": 1}
        for bad in ({"on": "click", "lead": 10}, {"on": "active", "lead": 10}, {"on": "session_end", "delay": 5},
                    {"on": "auth_success", "times": 0}):
            with self.assertRaises(Invalid):
                self.s.set_animations("message", [dict(bad, changes=[fade])])
        self.s.limits = {"parent": 100}
        with self.assertRaises(Invalid):
            self.s.set_animations("message", [{"on": "click", "duration": 200, "changes": [fade]}])

    def test_frame(self):
        self.s.set_animations("message", [{"on": "click", "duration": 100, "delay": 50,
            "changes": [{"prop": "opacity", "from": 0, "to": 1}],
            "move": {"type": "marked_to_real", "from": {"x": 0, "y": 0}}}])
        a = self.s.data["elements"]["message"]["animations"][0]
        real = {"x": 40, "y": 60}
        self.assertIsNone(frame(a, 0, real))
        self.assertEqual(frame(a, 100, real), {"opacity": .5, "x": 20, "y": 30})
        self.assertIsNone(frame(a, 150, real))

    def test_backup_restore_export_import(self):
        self.s.set("user_name", "font_size", 30)
        b = self.s.backup(self.d)
        self.s.reset()
        self.s.load(b)
        self.assertIn("30px", self.css())
        x = os.path.join(self.d, "x.json")
        self.s.export(x)
        self.s.reset()
        self.s.set("date", "font_size", 20)
        self.s.load(x, merge=True)
        self.assertEqual(len(self.s.data["elements"]), 2)

    def test_bad_file_does_not_wipe(self):
        self.s.set("date", "font_size", 20)
        p = os.path.join(self.d, "bad.json")
        for text in ("{oops", "[]", '{"version":1,"elements":5}'):
            with open(p, "w") as f:
                f.write(text)
            with self.assertRaises(Invalid):
                self.s.load(p)
        self.assertIn("date", self.s.data["elements"])

    def test_new_elements_get_controls(self):
        register(Element("new_thing", "New", "text", ".gu-e-new_thing"))
        welcome_item(0, "clock")
        for eid in ("new_thing", "welcome_0"):
            self.s.set(eid, "font_size", 22)
        self.assertIn(".gu-e-new_thing { font-size: 22px; }", self.css())

    def test_welcome_item_survives_restart(self):
        welcome_item(3, "text")
        self.s.set("welcome_3", "font_size", 40)
        self.s.save()
        del ELEMENTS["welcome_3"]
        self.assertIn("welcome_3", Store(self.s.path).data["elements"])


    def test_welcome_second_part(self):
        """welcome_N_b is the second text of a welcome item."""
        d, problems = clean({"version": 1, "elements": {
            "welcome_3_b": {"props": {"color": "#ff0000"}},
            "welcome_12_b": {"props": {"color": "#ff0000"}}}})
        self.assertIn("welcome_3_b", d["elements"])
        self.assertNotIn("welcome_12_b", d["elements"])
        self.assertEqual(ELEMENTS["welcome_3_b"].selector, ".gu-e-welcome_3_b")
    def test_position_space(self):
        def pos(eid, **kw):
            self.s.set(eid, "position", dict(x=50, y=50, **kw))
            return self.s.data["elements"][eid]["props"]["position"]
        self.assertEqual(pos("avatar")["space"], "keep")
        self.assertEqual(pos("avatar", space="release")["space"], "release")
        root = pos("panel", space="release", within="parent")
        self.assertNotIn("space", root)
        self.assertEqual(root["within"], "screen")
        with self.assertRaises(Invalid):
            pos("avatar", space="maybe")


if __name__ == "__main__":
    unittest.main()


class SpeedAndParent(unittest.TestCase):
    A = {"on": "login_shown", "duration": 400,
         "changes": [{"prop": "opacity", "from": 0, "to": 1}]}

    def store(self):
        return engine.Store(os.path.join(tempfile.mkdtemp(), "s.json"))

    def test_speed(self):
        a = engine.animation(ELEMENTS["avatar"], dict(self.A, speed=2))
        self.assertIsNone(frame(a, 200))
        self.assertAlmostEqual(frame(a, 100)["opacity"], 0.5)
        self.assertEqual(engine.animation(ELEMENTS["avatar"], self.A)["speed"], 1)
        with self.assertRaises(engine.Invalid):
            engine.animation(ELEMENTS["avatar"], dict(self.A, speed=9))

    def test_child_not_longer_than_parent(self):
        s = self.store()
        s.set_animations("go_button", [dict(self.A, duration=900)])  # no limit
        s.set_animations("password_box", [self.A])
        with self.assertRaises(engine.Invalid):
            s.set_animations("go_button", [dict(self.A, duration=900)])
        s.set_animations("go_button", [dict(self.A, duration=800, speed=2)])
        s.set_animations("go_button", [dict(self.A, on="click", duration=900)])
