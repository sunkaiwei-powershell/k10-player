import os
import time
from unihiker_k10 import screen, button, pin

LOG = "/btnlog.txt"

if not hasattr(screen, "canvas"):
    try:
        screen.init(dir=2)
        print("[INIT] screen ok")
    except Exception as e:
        print("[INIT] err", e)


def put(text, x, y, size=14, color=0x000000):
    screen.draw_text(text=text, x=x, y=y, font_size=size, color=color)


def rect(x, y, w, h, color):
    screen.draw_rect(x=x, y=y, w=w, h=h, bcolor=color, fcolor=color)


def wlog(s):
    print(s)
    try:
        f = open(LOG, "a")
        f.write(s + "\n")
        f.close()
    except Exception as e:
        print("[LOGERR]", e)


pins = {}
for n in (2, 3, 4):
    try:
        pins[n] = pin(n, pull=1)
    except Exception:
        try:
            pins[n] = pin(n)
        except Exception as e:
            print("[PINERR] %d %r" % (n, e))

btn_b = button(button.b)


def _noop():
    pass


btn_b.event_pressed = _noop
btn_b.event_released = _noop

screen.clear()
screen.show_bg(0xFFFFFF)
put("BUTTON TEST", 10, 2, 16)
put("RED=P2  BLUE=P3", 10, 24, 14)
put("press and watch", 10, 44, 14)
screen.show_draw()

base = {}
for n in sorted(pins):
    try:
        base[n] = pins[n].read_digital()
    except Exception as e:
        base[n] = -9
        print("[READERR]", n, e)
wlog("[INIT] " + " ".join("P%d=%d" % (n, base[n]) for n in sorted(base)))

state_y = {2: 80, 3: 104, 4: 128}
for n in sorted(pins):
    rect(8, state_y[n], 224, 18, 0xFFFFFF)
    put("P%d idle=%d now=%d" % (n, base[n], base[n]), 10, state_y[n], 14)
screen.show_draw()

prev = dict(base)
b_prev = 0
wlog("[READY] press RED / BLUE / B")

while True:
    dirty = False
    for n in sorted(pins):
        try:
            v = pins[n].read_digital()
        except Exception:
            continue
        if v != prev.get(n):
            prev[n] = v
            rect(8, state_y[n], 224, 18, 0xFFFFFF)
            put("P%d idle=%d now=%d" % (n, base[n], v), 10, state_y[n], 14)
            label = {2: "RED", 3: "BLUE"}.get(n, "P%d" % n)
            rect(8, 160, 224, 24, 0xFFFFFF)
            put("%s P%d -> %d" % (label, n, v), 10, 162, 16, 0x000000)
            dirty = True
            wlog("[EDGE] %s P%d %d->%d" % (label, n, base[n] if v else 1, v))
            time.sleep(0.06)

    b = btn_b.status()
    if b != b_prev:
        rect(8, 192, 224, 24, 0xFFFFFF)
        put("B P11 -> %d" % b, 10, 194, 16, 0x000000)
        dirty = True
        wlog("[EDGE] B P11 -> %d" % b)
    b_prev = b

    if dirty:
        screen.show_draw()

    time.sleep(0.015)
