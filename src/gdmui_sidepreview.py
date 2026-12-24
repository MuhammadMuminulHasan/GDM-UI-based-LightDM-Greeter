"""The small preview beside the settings pages: a sketch drawn from
the settings not yet applied. layout() is plain Python; widget() needs GTK."""
import time

import gdmuicommon as common

W, H = 1280.0, 800.0            # the screen the sketch stands for


def _n(cfg, key, default):
    try:
        return float(cfg.get(key, default))
    except (TypeError, ValueError):
        return float(default)


def _on(cfg, key):
    return str(cfg.get(key, "")).lower() in ("true", "1")


def _place(x, y, anchor, w, h):
    """Top-left corner of a w x h box whose anchor point is at x %, y %."""
    ax, ay = common.ANCHORS[common.anchor_of(anchor)]
    left, top = W * x / 100.0 - w * ax, H * y / 100.0 - h * ay
    return max(0, min(W - w, left)), max(0, min(H - h, top))


def _text(shapes, x, y, anchor, text, size, colour):
    w, h = min(W, len(text) * size * 0.55), size * 1.25
    left, top = _place(x, y, anchor, w, h)
    shapes.append(("text", left, top, w, h, text, size,
                   colour if common.valid_color(colour) else "#ffffff"))


def _now(fmt):
    try:
        return time.strftime(fmt)
    except (ValueError, UnicodeError):
        return fmt


def _welcome(cfg, shapes):
    for it in common.parse_items(cfg.get("welcome_items")) or []:
        kind, col = it["type"], it.get("color", "")
        if kind == "statusbar":
            if it["show_date"]:
                _text(shapes, it["dx"], it["dy"], it["danchor"],
                      _now(it["date_format"]), it["date_size"], col)
            if it["show_status"]:
                s = it["status_size"]
                left, top = _place(it["sx"], it["sy"], it["sanchor"], s * 3, s)
                for k in (0, 1):
                    shapes.append(("rect", left + k * s * 2, top, s, s, 3, 0.8))
            continue
        if kind == "vclock":
            text, size = _now(it["hour_format"]), it["size"]
        elif kind == "clock":
            text, size = _now(it["time_format"]), it["size"]
        elif kind == "weekday":
            text, size = _now(it["format"]), it["size"]
        elif kind == "text":
            text, size = (it["text"].splitlines() or [""])[0], it["size"]
        elif kind == "weather":
            text, size = it["city"] or "Weather", it["size"]
        elif kind == "countdown":
            text, size = it["label"], it["size"]
        elif kind == "calendar":
            text, size = _now("%B %Y"), it["size"]
        elif kind == "dayline":
            text, size = "Line of the day", it["size"]
        elif kind == "sun":
            text, size = "Sunrise / Sunset", it["size"]
        else:
            text, size = "News headline", it["size"]
        if kind == "vclock":        # minutes under the hours
            low = _now(it["minute_format"])
            w, h = size * 1.3, size * 2.4 + it["line_gap"]
            left, top = _place(it["x"], it["y"], it["anchor"], w, h)
            for k, part, c in ((0, text, col), (1, low, it.get("color2", ""))):
                shapes.append(("text", left, top + k * (h / 2), w, h / 2, part,
                               size, c if common.valid_color(c) else "#ffffff"))
        else:
            _text(shapes, it["x"], it["y"], it["anchor"], text, size, col)


def _login(cfg, looks, shapes, user):
    def prop(eid, key, default):
        return looks.get(eid, {}).get("props", {}).get(key, default)

    def number(eid, key, default):
        v = prop(eid, key, default)
        return v if isinstance(v, (int, float)) and v > 0 else default

    def box(eid, w, h, y):
        pos = prop(eid, "position", None)
        if pos:
            return _place(pos["x"], pos["y"], pos.get("anchor"), w, h)
        return (W - w) / 2.0, y

    size = number("avatar", "width", _n(cfg, "avatar_size", 180))
    left, top = box("avatar", size, size, H * 0.24)
    shapes.append(("circle", left, top, size, size))
    y = H * 0.24 + size + 16
    name_size = number("user_name", "font_size", 22)
    w = len(user) * name_size * 0.55
    left, top = box("user_name", w, name_size * 1.3, y)
    shapes.append(("text", left, top, w, name_size * 1.3, user, name_size,
                   "#ffffff"))
    y += name_size * 1.3 + 14
    w = number("password_box", "width", _n(cfg, "entry_width", 230))
    h = number("password_box", "height", _n(cfg, "entry_height", 40))
    r = prop("password_box", "border_radius", _n(cfg, "entry_radius", 22))
    left, top = box("password_box", w, h, y)
    shapes.append(("rect", left, top, w, h, r, _n(cfg, "entry_opacity", 0.4)))
    if _on(cfg, "welcome_text_show"):
        _text(shapes, 50, 16, "center", str(cfg.get("welcome_text", "")), 30,
              "#ffffff")


def layout(cfg, looks, view, user):
    """Shapes to draw. view: "welcome" or "login"; looks: element looks."""
    shapes = [("rect", 0, 0, W, max(28, _n(cfg, "panel_height", 0)), 0,
               _n(cfg, "panel_opacity", 0.4))]
    if view == "welcome" and _on(cfg, "lock_screen"):
        _welcome(cfg, shapes)
    else:
        _login(cfg, looks, shapes, user)
    return shapes


def widget(get_state):
    """A drawing area; get_state() -> (cfg, looks, view, user)."""
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Gdk, GdkPixbuf, Gtk, Pango, PangoCairo
    cache = {}

    def picture(path, w, h):
        if cache.get("key") != (path, w, h):
            try:
                pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, w, h, False)
            except Exception:           # missing or unreadable picture
                pix = None
            cache.update(key=(path, w, h), pix=pix)
        return cache["pix"]

    def draw(area, cr):
        cfg, looks, view, user = get_state()
        w = area.get_allocated_width()
        h = int(w * H / W)
        pix = picture(cfg.get("background", ""), w, h)
        if pix:
            Gdk.cairo_set_source_pixbuf(cr, pix, 0, 0)
            cr.rectangle(0, 0, w, h)
            cr.fill()
        else:
            cr.set_source_rgb(0.12, 0.13, 0.17)
            cr.rectangle(0, 0, w, h)
            cr.fill()
        cr.rectangle(0, 0, w, h)
        cr.clip()
        cr.set_source_rgba(0, 0, 0, _n(cfg, "dim", 0.3) if view == "login" else 0)
        cr.paint()
        cr.scale(w / W, w / W)
        for s in layout(cfg, looks, view, user):
            kind, x, y, sw, sh = s[:5]
            if kind == "rect":
                r = min(s[5], sw / 2.0, sh / 2.0)
                cr.new_sub_path()
                for cx, cy, a in ((x + sw - r, y + r, -1), (x + sw - r, y + sh - r, 0),
                                  (x + r, y + sh - r, 1), (x + r, y + r, 2)):
                    cr.arc(cx, cy, r, a * 1.5708, (a + 1) * 1.5708)
                cr.close_path()
                cr.set_source_rgba(1, 1, 1, s[6] * 0.6)
                cr.fill()
            elif kind == "circle":
                cr.arc(x + sw / 2, y + sh / 2, sw / 2, 0, 6.2832)
                cr.set_source_rgba(1, 1, 1, 0.6)
                cr.fill()
            else:
                text = area.create_pango_layout(s[5])
                font = Pango.FontDescription("Sans")
                font.set_absolute_size(s[6] * Pango.SCALE)
                text.set_font_description(font)
                tw = text.get_pixel_size()[0]
                rgb = [int(s[7][i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
                cr.set_source_rgb(*rgb)
                cr.move_to(x + (sw - tw) / 2.0, y)
                PangoCairo.show_layout(cr, text)

    area = Gtk.DrawingArea()
    area.set_size_request(230, int(230 * H / W))
    area.set_valign(Gtk.Align.START)
    area.connect("draw", draw)
    return area
