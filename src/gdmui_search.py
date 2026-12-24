"""Search over the settings app and the count of unsaved changes.
Plain Python (the widgets are only walked through their methods)."""
import json


def find(entries, query, limit=12):
    """entries: (text, page, tab, target). Every word of the query must be in
    the text, page or tab; matches in the text itself come first."""
    words = query.casefold().split()
    if not words:
        return []
    hits, seen = [], set()
    for e in entries:
        text, page, tab = e[0], e[1], e[2]
        whole = " ".join((text, page, tab)).casefold()
        if (text, page, tab) in seen or not all(w in whole for w in words):
            continue
        seen.add((text, page, tab))
        hits.append((0 if all(w in text.casefold() for w in words) else 1,
                     len(hits), e))
    return [h[2] for h in sorted(hits, key=lambda h: h[:2])][:limit]


def texts(widget, is_label):
    """(text, label widget) of every shown, short label under a widget."""
    if not widget.get_visible():
        return
    if is_label(widget):
        text = widget.get_text().strip()
        if 2 < len(text) <= 80:          # longer ones are explanations
            yield text, widget
        return
    children = getattr(widget, "get_children", None)
    for child in children() if children else ():
        yield from texts(child, is_label)


def changes(saved_conf, conf, saved_style, style):
    """How many settings and element looks differ from what is saved.
    saved_style / style: the JSON texts of StyleState."""
    n = sum(1 for k in set(saved_conf) | set(conf)
            if saved_conf.get(k) != conf.get(k))
    a = json.loads(saved_style).get("elements", {})
    b = json.loads(style).get("elements", {})
    return n + sum(1 for k in set(a) | set(b) if a.get(k) != b.get(k))
