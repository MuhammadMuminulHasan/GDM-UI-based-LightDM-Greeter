import datetime as dt
import unittest

import gdmui_widgets as w
import gdmuicommon as common


class Widgets(unittest.TestCase):
    def test_countdown_and_line(self):
        today = dt.date(2026, 12, 23)
        self.assertEqual(w.days_left("2026-12-25", today), 2)
        self.assertIsNone(w.days_left("25/12/2026", today))
        self.assertEqual(w.day_line("\n\n", today), "")
        self.assertNotEqual(w.day_line("a\nb", today),
                            w.day_line("a\nb", today + dt.timedelta(1)))

    def test_calendar(self):
        head, weeks = w.month_weeks(dt.date(2026, 12, 23), "sun")
        self.assertEqual(head[0].weekday(), 6)
        self.assertEqual(max(max(r) for r in weeks), 31)

    def test_sun(self):   # Dhaka, winter: about 00:37 and 11:17 UTC
        rise, sett = w.sun_times(dt.date(2026, 12, 23), "23.81", "90.41")
        hours = [dt.datetime.fromtimestamp(t, dt.timezone.utc) for t in (rise, sett)]
        self.assertAlmostEqual(hours[0].hour * 60 + hours[0].minute, 37, delta=4)
        self.assertAlmostEqual(hours[1].hour * 60 + hours[1].minute, 677, delta=4)
        self.assertIsNone(w.sun_times(dt.date(2026, 6, 21), "80", "0"))
        self.assertIsNone(w.sun_times(dt.date(2026, 6, 21), "", ""))

    def test_network(self):
        import os, tempfile
        d = tempfile.mkdtemp()

        def card(name, up, wifi=False, real=True):
            c = os.path.join(d, name)
            os.makedirs(c)
            for sub in (["device"] if real else []) + (["wireless"] if wifi else []):
                os.mkdir(os.path.join(c, sub))
            for key, val in (("type", "1"), ("operstate", "up" if up else "down")):
                with open(os.path.join(c, key), "w") as f:
                    f.write(val)
        self.assertEqual(w.network_kind(d, "/nonexistent"), (None, False))
        card("docker0", True, real=False)
        card("eth0", False)
        self.assertEqual(w.network_kind(d, "/x"), ("wired", False))
        card("wlan0", True, wifi=True)
        self.assertEqual(w.network_kind(d, "/x"), ("wifi", True))
        card("eth1", True)
        self.assertEqual(w.network_kind(d, "/x"), ("wired", True))
        route = os.path.join(d, "route")
        with open(route, "w") as f:
            f.write("Iface Destination\nwlan0 00000000 x\n")
        self.assertEqual(w.network_kind(d, route), ("wifi", True))

    def test_cycle_by_sun(self):
        sun = dict(common.new_item("sun"), lat="23.81", lon="90.41")
        day = dt.date(2026, 12, 23)
        a, b = common.cycle_times([sun], "06:00", "18:00", True, day)
        self.assertNotEqual((a, b), ("06:00", "18:00"))
        self.assertEqual(common.cycle_times([], "06:00", "18:00", True, day),
                         ("06:00", "18:00"))
        self.assertEqual(common.cycle_times([sun], "07:00", "19:00", False),
                         ("07:00", "19:00"))

    def test_saved_items(self):
        items = [common.new_item(k) for k in
                 ("countdown", "countdown", "calendar", "dayline", "sun", "sun")]
        items[3]["quotes"] = "one\ntwo %\n" + "x" * 500
        got = common.parse_items(common.dump_items(items))
        self.assertEqual([i["type"] for i in got],
                         ["countdown", "countdown", "calendar", "dayline", "sun"])
        self.assertEqual(got[3]["quotes"], items[3]["quotes"])


if __name__ == "__main__":
    unittest.main()
