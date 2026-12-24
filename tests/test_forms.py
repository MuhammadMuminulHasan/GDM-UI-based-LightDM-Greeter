import unittest
from gu_style import forms
from gu_style.engine import Invalid


class T(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(forms.parse("password_box", "padding", "8, 12"), [8, 12])
        self.assertEqual(forms.parse("password_box", "width", " auto "), "auto")
        for bad in (("password_box", "width", "abc"), ("avatar", "opacity", "2"),
                    ("user_name", "font_size", "")):
            with self.assertRaises(Invalid):
                forms.parse(*bad)

    def test_old_values_can_be_ticked(self):
        for eid, key, old in (("avatar", "width", 180.0),
                              ("password_box", "height", 40.0),
                              ("user_row", "width", 0.0)):
            forms.parse(eid, key, forms.show_old(old))
        self.assertEqual(forms.show(0.5), "0.5")

    def test_zero_is_not_auto_for_a_radius(self):
        for old, (low, _high, _d) in forms.OLD_RANGE.items():
            if low == 0:
                self.assertEqual(forms.old_number(old, forms.show_old(0, old)), 0)

    def test_only_what_applies(self):
        self.assertEqual(forms.applicable("loading"), ("width", "color"))
        self.assertNotIn("position", forms.applicable("keypad_key"))
        self.assertIn("position", forms.applicable("password_box"))
        self.assertIn("color.hover", forms.keys("go_button"))

    def test_every_element_exists(self):
        for eid in forms.LOGIN:
            self.assertTrue(forms.keys(eid), eid)
            self.assertTrue(forms.animatable(eid))


class OldSettings(unittest.TestCase):
    def test_every_pair_has_a_range(self):
        self.assertEqual(set(forms.OLD_KEYS.values()), set(forms.OLD_RANGE))

    def test_numbers(self):
        self.assertEqual(forms.old_number("avatar_size", " 250px "), 250)
        self.assertEqual(forms.old_number("avatar_size", "9999"), 400)
        self.assertEqual(forms.old_number("user_row_width", "auto"), 0)
        for bad in ("auto", "50%", "", "inf", "nan"):
            with self.assertRaises(forms.Invalid):
                forms.old_number("entry_width", bad)
