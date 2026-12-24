"""The two side panels of the settings window (page list and
preview). Wide window: docked beside the pages, open. Narrow window: collapsed;
their button slides them over the pages, so they never widen the window."""
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib  # noqa: E402


class Drawer:
    def __init__(self, overlay, body, content, at_end, wide_from, icon, name):
        self.overlay, self.body, self.at_end = overlay, body, at_end
        self.wide_from, self.wide, self._sync = wide_from, None, False
        self.content = content
        self.others = []
        self.panel = Gtk.Box()
        edge = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        for part in ((edge, content) if at_end else (content, edge)):
            self.panel.pack_start(part, part is content, part is content, 0)
        self.panel.get_style_context().add_class("background")
        self.panel.set_halign(Gtk.Align.END if at_end else Gtk.Align.START)
        self.panel.show_all()
        self.panel.set_no_show_all(True)
        self.panel.hide()
        self.button = Gtk.ToggleButton()
        self.button.add(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.BUTTON))
        self.button.set_tooltip_text(name)
        self.button.get_accessible().set_name(name)
        self.button.connect("toggled", self._toggled)

    def _toggled(self, button):
        if self._sync:
            return
        if button.get_active() and not self.wide:
            for other in self.others:       # one sliding panel at a time
                if not other.wide:
                    other.show(False)
        self.show(button.get_active())

    def show(self, on):
        self._sync = True
        self.button.set_active(on)
        self._sync = False
        self.panel.set_visible(on)

    def need(self):
        """The room this panel takes when docked."""
        return self.content.get_preferred_width()[0] + 2

    def fit(self, width, limit):
        """Acts only when the window crosses the limit, so a panel the user
        opened or closed by hand stays that way until then."""
        wide = width >= max(self.wide_from, limit)
        if wide == self.wide:
            return
        self.wide = wide
        parent = self.panel.get_parent()
        if parent is not None:
            parent.remove(self.panel)
        if wide:
            self.body.pack_start(self.panel, False, False, 0)
            self.body.reorder_child(self.panel, -1 if self.at_end else 0)
        else:
            self.overlay.add_overlay(self.panel)
        self.show(wide)

    def close_if_narrow(self):
        if not self.wide:
            self.show(False)


def watch(window, drawers, holder, middle):
    """Docks or collapses the panels as the window is resized. holder is the
    scroller round the docked row (so that docked panels never stop the window
    from getting narrower); middle is the pages between the panels."""
    for d in drawers:
        d.others = [o for o in drawers if o is not d]
    state = {"width": window.get_default_size()[0], "waiting": False}

    def apply():
        state["waiting"] = False
        least = middle.get_preferred_width()[0]
        holder.set_min_content_width(least)      # the pages are never cut off
        limit = least + 24                       # window borders
        for d in drawers:
            limit += d.need()
            d.fit(state["width"], limit)
        return False

    def resized(_w, event):
        state["width"] = event.width
        if not state["waiting"]:
            state["waiting"] = True
            GLib.idle_add(apply)        # not while GTK is laying out
        return False

    def again():
        apply()                         # a page can grow without a resize
        return True

    apply()
    window.connect("configure-event", resized)
    GLib.timeout_add(700, again)
