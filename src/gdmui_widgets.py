"""The plain-Python parts of the welcome-screen items countdown,
calendar, line of the day and sunrise / sunset. No GTK, nothing online."""
import calendar
import datetime
import math
import os


def days_left(text, today=None):
    """Days until "YYYY-MM-DD" (negative: past), or None if not a date."""
    try:
        y, m, d = (int(p) for p in text.strip().split("-"))
        target = datetime.date(y, m, d)
    except (ValueError, AttributeError, OverflowError):
        return None
    return (target - (today or datetime.date.today())).days


def month_weeks(today, week_start="mon"):
    """(weekday dates for the header, weeks of day numbers, 0 = outside)."""
    first = 6 if week_start == "sun" else 0
    # 2024-01-01 was a Monday
    head = [datetime.date(2024, 1, 1) + datetime.timedelta((first + i) % 7)
            for i in range(7)]
    weeks = calendar.Calendar(first).monthdayscalendar(today.year, today.month)
    return head, weeks


def day_line(text, today=None):
    """One non-empty line of the text, the next one each day."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        return ""
    return lines[(today or datetime.date.today()).toordinal() % len(lines)]


def coordinates(lat, lon):
    try:
        a, b = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    if not (-90 <= a <= 90 and -180 <= b <= 180):
        return None
    return a, b


def sun_times(day, lat, lon):
    """(sunrise, sunset) as POSIX timestamps, or None (no coordinates, or the
    sun does not rise or set that day). Good to a minute or two."""
    place = coordinates(lat, lon)
    if place is None:
        return None
    lat, lon = place
    n = (day - datetime.date(2000, 1, 1)).days - lon / 360.0
    m = math.radians((357.5291 + 0.98560028 * n) % 360)
    c = (1.9148 * math.sin(m) + 0.02 * math.sin(2 * m)
         + 0.0003 * math.sin(3 * m))
    lam = math.radians((math.degrees(m) + c + 180 + 102.9372) % 360)
    noon = n + 0.0053 * math.sin(m) - 0.0069 * math.sin(2 * lam)
    dec = math.asin(math.sin(lam) * math.sin(math.radians(23.4397)))
    phi = math.radians(lat)
    bottom = math.cos(phi) * math.cos(dec)
    if abs(bottom) < 1e-9:
        return None
    cos_w = (math.sin(math.radians(-0.833))
             - math.sin(phi) * math.sin(dec)) / bottom
    if not -1 <= cos_w <= 1:
        return None
    w = math.degrees(math.acos(cos_w)) / 360.0
    epoch = datetime.datetime(2000, 1, 1, 12,
                              tzinfo=datetime.timezone.utc).timestamp()
    return epoch + (noon - w) * 86400, epoch + (noon + w) * 86400


def _read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return ""


def network_kind(sys_net="/sys/class/net", route="/proc/net/route"):
    """(kind, up): ("wired" or "wifi", True) for the connection in
    use, (kind, False) when there is a card but nothing is connected, or
    (None, False). Only real cards count, not VPN, bridge or container ones."""
    cards = {}                                   # name -> (kind, connected)
    try:
        names = sorted(os.listdir(sys_net))
    except OSError:
        names = []
    for name in names:
        d = os.path.join(sys_net, name)
        if not os.path.exists(os.path.join(d, "device")):
            continue
        wifi = any(os.path.exists(os.path.join(d, x))
                   for x in ("wireless", "phy80211"))
        if not wifi and _read(os.path.join(d, "type")) != "1":
            continue
        cards[name] = ("wifi" if wifi else "wired",
                       _read(os.path.join(d, "operstate")) == "up"
                       or _read(os.path.join(d, "carrier")) == "1")
    for line in _read(route).splitlines()[1:]:   # the default route wins
        f = line.split()
        if len(f) > 1 and f[1] == "00000000" and cards.get(f[0], ("", False))[1]:
            return cards[f[0]]
    for want in (("wired", True), ("wifi", True), ("wifi", False),
                 ("wired", False)):
        if want in cards.values():
            return want
    return None, False
