"""The preview of the top panel on the Top panel page. It never
overlaps: when the room gets small the names give way to small symbols, and
at last the symbols themselves shrink. layout() is plain Python."""

GAP, EDGE, ICON = 4.0, 6.0, 28.0
COLOURS = {
    "hostname": "#8ab4f8", "clock": "#fdd663", "layout": "#c58af9",
    "session": "#78d9ec", "battery": "#81c995", "wifi": "#a8c7fa",
    "sound": "#fcad70", "a11y": "#ff8bcb", "power": "#f28b82",
    "text": "#e8eaed",
}
# which kinds keep their name, from roomy to tight
LEVELS = (None, ("clock", "text"), ("clock",), ())


def layout(items, names, width):
    """items: [(kind, align)], names: width of each full chip.
    Returns ([(x, w, named) in item order], scale)."""
    avail = max(1.0, width - 2 * EDGE)
    for keep in LEVELS:
        named = [keep is None or kind in keep for kind, _a in items]
        widths = [names[i] if named[i] else ICON for i in range(len(items))]
        total = sum(widths) + GAP * max(0, len(items) - 1)
        if total <= avail:
            break
    scale = min(1.0, avail / total) if total else 1.0
    widths = [w * scale for w in widths]
    gap = GAP * scale
    out = [None] * len(items)
    group = {a: [i for i, (_k, al) in enumerate(items) if al == a]
             for a in ("left", "center", "right")}

    x = EDGE
    for i in group["left"]:
        out[i] = (x, widths[i], named[i])
        x += widths[i] + gap
    left_end = x
    x = width - EDGE
    for i in group["right"]:          # the first Right item is at the edge
        x -= widths[i]
        out[i] = (x, widths[i], named[i])
        x -= gap
    right_start = x
    mid = sum(widths[i] + gap for i in group["center"]) - gap
    x = max(left_end, min((width - mid) / 2.0, right_start - mid))
    for i in group["center"]:
        out[i] = (x, widths[i], named[i])
        x += widths[i] + gap
    return out, scale


def hit(boxes, x):
    """Index of the chip under x, or None."""
    for i, (left, w, _n) in enumerate(boxes):
        if left <= x <= left + w:
            return i
    return None


def _symbol(cr, kind, cx, cy):
    """A small drawing (about 14 px) for one kind of item."""
    def line(*points):
        cr.move_to(cx + points[0][0], cy + points[0][1])
        for px, py in points[1:]:
            cr.line_to(cx + px, cy + py)
        cr.stroke()

    def rect(x, y, w, h):
        cr.rectangle(cx + x, cy + y, w, h)
        cr.stroke()

    def arc(x, y, r, a=0.0, b=6.2832):
        cr.new_sub_path()
        cr.arc(cx + x, cy + y, r, a, b)
        cr.stroke()

    cr.set_line_width(1.5)
    if kind == "hostname":                     # a monitor
        rect(-7, -6, 14, 9)
        line((-4, 6), (4, 6))
        line((0, 3), (0, 6))
    elif kind == "clock":
        arc(0, 0, 7)
        line((0, -4), (0, 0), (3, 2))
    elif kind == "layout":                     # a keyboard
        rect(-8, -5, 16, 10)
        line((-5, -2), (-3, -2))
        line((-1, -2), (1, -2))
        line((3, -2), (5, -2))
        line((-4, 2), (4, 2))
    elif kind == "session":                    # a window
        rect(-7, -6, 14, 12)
        line((-7, -2), (7, -2))
    elif kind == "battery":
        rect(-8, -4, 14, 8)
        line((7, -2), (7, 2))
        cr.rectangle(cx - 6, cy - 2, 7, 4)
        cr.fill()
    elif kind == "wifi":                       # internet: a globe
        arc(0, 0, 7)
        line((-7, 0), (7, 0))
        cr.save()
        cr.translate(cx, cy)
        cr.scale(0.45, 1.0)
        cr.new_sub_path()
        cr.arc(0, 0, 7, 0, 6.2832)
        cr.restore()
        cr.stroke()
    elif kind == "sound":
        line((-7, -2), (-4, -2), (0, -6), (0, 6), (-4, 2), (-7, 2), (-7, -2))
        arc(1, 0, 4, -0.8, 0.8)
    elif kind == "a11y":                       # a person
        arc(0, -5, 1.8)
        line((-6, -2), (6, -2))
        line((0, -2), (0, 2), (-4, 7))
        line((0, 2), (4, 7))
    elif kind == "power":
        arc(0, 1, 6, -1.0, 4.14)
        line((0, -8), (0, 0))
    else:                                      # a text box: "T"
        line((-5, -6), (5, -6))
        line((0, -6), (0, 6))


def widget(get_state, clicked):
    """get_state() -> ([(kind, align, name)], selected). clicked(index) is
    called when a chip is pressed."""
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Gdk, Gtk, Pango, PangoCairo
    seen = {"boxes": []}

    def rgb(hexa):
        return [int(hexa[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]

    def rounded(cr, x, y, w, h, r):
        r = min(r, w / 2.0, h / 2.0)
        cr.new_sub_path()
        for px, py, a in ((x + w - r, y + r, -1), (x + w - r, y + h - r, 0),
                          (x + r, y + h - r, 1), (x + r, y + r, 2)):
            cr.arc(px, py, r, a * 1.5708, (a + 1) * 1.5708)
        cr.close_path()

    def draw(area, cr):
        items, selected = get_state()
        width = area.get_allocated_width()
        height = area.get_allocated_height()
        rounded(cr, 0, 0, width, height, 10)
        cr.set_source_rgb(0.10, 0.10, 0.14)
        cr.fill()
        texts = []
        for _k, _a, name in items:
            text = area.create_pango_layout(name)    # shapes Bangla right
            text.set_font_description(Pango.FontDescription("Sans 9"))
            texts.append(text)
        names = [t.get_pixel_size()[0] + 34 for t in texts]
        boxes, scale = layout([(k, a) for k, a, _n in items], names, width)
        seen["boxes"] = boxes
        for i, ((x, w, named), (kind, _a, _n)) in enumerate(zip(boxes, items)):
            colour = rgb(COLOURS.get(kind, "#e8eaed"))
            rounded(cr, x, 6, w, height - 12, 8)
            cr.set_source_rgba(*colour, 0.32 if i == selected else 0.13)
            cr.fill()
            if i == selected:
                rounded(cr, x, 6, w, height - 12, 8)
                cr.set_source_rgb(*colour)
                cr.set_line_width(1.5)
                cr.stroke()
            cr.set_source_rgb(*colour)
            cr.save()
            cr.translate(x + (14 if named else w / 2.0), height / 2.0)
            cr.scale(scale, scale)
            _symbol(cr, kind, 0, 0)
            cr.restore()
            if named:
                th = texts[i].get_pixel_size()[1]
                cr.save()
                cr.translate(x + 26 * scale, height / 2.0)
                cr.scale(scale, scale)
                cr.move_to(0, -th / 2.0)
                PangoCairo.show_layout(cr, texts[i])
                cr.restore()
        return False

    def press(_area, event):
        i = hit(seen["boxes"], event.x)
        if i is not None:
            clicked(i)
        return True

    area = Gtk.DrawingArea()
    area.set_size_request(-1, 42)
    area.set_hexpand(True)
    area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    area.connect("draw", draw)
    area.connect("button-press-event", press)
    return area
