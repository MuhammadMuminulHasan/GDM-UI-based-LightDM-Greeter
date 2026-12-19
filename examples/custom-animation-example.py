"""Example loading animation for the GDM-UI-based LightDM greeter.

A custom animation is a Python file with ONE function:

    draw(cr, w, h, t)

  cr  a pycairo context, already moved to a w x h square
  w,h the size of that square (SIZE below)
  t   seconds since the animation started

Optional: SIZE (pixels, 16..400). The greeter also sets FG = (r, g, b), the
text colour, before each frame. Only pycairo and the standard library are
needed, so the same draw() works in any program that can give it a cairo
context. Keep it fast (about 25 frames a second) and never wait or block.
Select the file in gdm-ui-greeter-settings > Animations, then press Apply.
"""
import math

SIZE = 64
FG = (1.0, 1.0, 1.0)       # replaced by the greeter


def draw(cr, w, h, t):
    cx, cy, r = w / 2.0, h / 2.0, w / 2.0 - 6
    for i in range(3):                     # three orbiting dots
        a = t * 3.0 + i * 2.0 * math.pi / 3.0
        cr.set_source_rgba(FG[0], FG[1], FG[2], 1.0 - i * 0.3)
        cr.arc(cx + r * math.cos(a), cy + r * math.sin(a), 5, 0, 2 * math.pi)
        cr.fill()
