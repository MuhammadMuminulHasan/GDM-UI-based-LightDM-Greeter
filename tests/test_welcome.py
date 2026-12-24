import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import gdmuicommon as common
from gu_style import welcome_item
from gu_style.engine import clean, VERSION


def parse(*items):
    return common.parse_items(json.dumps(list(items)))


class WelcomeIds(unittest.TestCase):
    def test_old_items_keep_their_number(self):
        items = parse({"type": "clock"}, {"type": "bad"}, {"type": "text"})
        self.assertEqual([i["id"] for i in items], ["0", "1"])

    def test_id_survives_remove_reorder_and_save(self):
        items = parse({"type": "clock"}, {"type": "text"}, {"type": "news"})
        items = common.parse_items(common.dump_items([items[2], items[1]]))
        self.assertEqual([i["id"] for i in items], ["2", "1"])

    def test_duplicate_or_bad_id_is_replaced(self):
        items = parse({"type": "text", "id": "1"}, {"type": "text", "id": "1"},
                      {"type": "text", "id": "x y"})
        self.assertEqual(len({i["id"] for i in items}), 3)

    def test_default_screen_is_stable(self):
        a, b = common.legacy_items(None), common.legacy_items(None)
        self.assertEqual([i["id"] for i in a], ["0", "1"])
        self.assertEqual(a, b)

    def test_new_id_is_valid(self):
        iid = common.new_item_id()
        self.assertTrue(common.ITEM_ID.fullmatch(iid))
        e = welcome_item(iid, "text", "b")
        self.assertEqual(e.selector, ".gu-e-welcome_%s_b" % iid)

    def test_saved_looks_load(self):
        ids = ["welcome_0", "welcome_11_b", "welcome_n0123abcd"]
        data, problems = clean({"version": VERSION,
                                "elements": {i: {} for i in ids}})
        self.assertFalse([p for p in problems if "unknown" in p])

    def test_pencil_rows(self):
        from gu_style import forms, ELEMENTS
        for kind in common.ITEM_TYPES:
            own, shared = forms.welcome_rows(common.new_item(kind))
            self.assertTrue(own, kind)
            for eid, _name in shared:
                self.assertIn(eid, ELEMENTS)
        item = dict(common.new_item("statusbar"), show_date=False)
        own, shared = forms.welcome_rows(item)
        self.assertEqual((own, [e for e, _n in shared]), ([], ["status_icons"]))

    def test_saved_label_gets_kind(self):
        welcome_item("n11111111", "saved")
        self.assertIn("(news)", welcome_item("n11111111", "news").label)

    def test_no_item_setting_is_lost(self):
        from gu_style import forms
        for kind in common.ITEM_TYPES:
            item = common.new_item(kind)
            item = common.clean_item(item)
            reach = {s[1] for s in forms.welcome_outside(kind)}
            own, shared = forms.welcome_rows(item)
            parts = [p for p, _n in own] + \
                [e for e, _n in shared if e == "status_icons"]
            for part in parts:
                specs, place = forms.welcome_in_pencil(item, part)
                reach |= {s[1] for s in specs + place}
                reach |= set(forms.welcome_quick(item, part))
            need = set(item) - {"type", "id"}
            if kind == "statusbar":     # its own places are used instead
                need -= {"x", "y", "anchor"}
            self.assertEqual(need - reach, set(), kind)

    def test_quick_set(self):
        from gu_style import forms
        from gu_style.engine import Store
        store = Store.__new__(Store)
        store.data = {"version": VERSION, "elements": {}}
        forms.quick_set(store, "password_box", "width", "240")
        self.assertEqual(store.data["elements"]["password_box"]["props"],
                         {"width": 240})
        forms.quick_set(store, "password_box", "width", " ")
        self.assertEqual(store.data["elements"]["password_box"]["props"], {})


if __name__ == "__main__":
    unittest.main()
