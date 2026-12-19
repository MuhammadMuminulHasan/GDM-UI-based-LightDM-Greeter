#!/usr/bin/python3
"""Set the root-window pointer from the session's own cursor settings.

The login screen leaves its pointer on the X root window, so the desktop
background and panels would keep that pointer. GTK in THIS process reads the
person's cursor theme and size from the session (XSETTINGS), so the pointer
made here is exactly the one their GTK programs show."""
import sys

try:
    import gi
    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gdk, Gtk
    display = Gdk.Display.get_default()
    if display is None:
        sys.exit("no display")
    st = Gtk.Settings.get_default()
    cur = Gdk.Cursor.new_from_name(display, "left_ptr")
    if cur is None:
        sys.exit("no left_ptr cursor in theme")
    Gdk.get_default_root_window().set_cursor(cur)
    display.flush()
    display.sync()
    print("root pointer set: theme=%s size=%s" % (
        st.get_property("gtk-cursor-theme-name"),
        st.get_property("gtk-cursor-theme-size")))
except SystemExit:
    raise
except Exception as e:                    # the shell script falls back
    print("failed: %s" % e)
    sys.exit(1)
