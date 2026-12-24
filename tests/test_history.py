import os, tempfile, unittest
import gdmui_history as h


class HistoryTest(unittest.TestCase):
    def test_steps(self):
        x = h.History(1)
        for v in (2, 3, 3):          # 2 was only passed through
            x.look(v)
        self.assertEqual(x.undo(3), 1)
        self.assertEqual(x.redo(1), 3)
        self.assertIsNone(x.redo(3))

    def test_unrecorded_change_and_new_branch(self):
        x = h.History(1)
        self.assertEqual(x.undo(5), 1)   # undone before the timer saw it
        self.assertTrue(x.can_redo(1))
        x.look(7); x.look(7)
        self.assertFalse(x.can_redo(7))

    def test_prefs(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a", "p.json")
            self.assertEqual(h.load_prefs(p), {})
            h.save_prefs(p, {"demo_pin_cb": True})
            self.assertEqual(h.load_prefs(p), {"demo_pin_cb": True})
