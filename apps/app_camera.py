import math
import os
import sys
import time
from unihiker_k10 import screen, button
from k10_base import Camera

W = 240
H = 320
ROW = W * 2
SIZE = ROW * H

cam = Camera()
cam.init()
screen.clear()
screen.show_bg(0x000000)
screen.show_draw()
print("[CAM] start")


def bmp_save(path, data):
    row = W * 3
    pad = (4 - row % 4) % 4
    size = 54 + (row + pad) * H
    f = open(path, "wb")
    f.write(b"BM")
    f.write(size.to_bytes(4, "little"))
    f.write(b"\x00\x00\x00\x00")
    f.write((54).to_bytes(4, "little"))
    f.write((40).to_bytes(4, "little"))
    f.write(W.to_bytes(4, "little"))
    f.write(H.to_bytes(4, "little"))
    f.write((1).to_bytes(2, "little"))
    f.write((24).to_bytes(2, "little"))
    f.write((0).to_bytes(4, "little"))
    f.write(((row + pad) * H).to_bytes(4, "little"))
    f.write((2835).to_bytes(4, "little"))
    f.write((2835).to_bytes(4, "little"))
    f.write((0).to_bytes(4, "little"))
    f.write((0).to_bytes(4, "little"))
    padb = b"\x00" * pad
    for y in range(H - 1, -1, -1):
        off = y * ROW
        buf = bytearray()
        for x in range(W):
            v = data[off] | (data[off + 1] << 8)
            r = (v >> 11) & 0x1F
            g = (v >> 5) & 0x3F
            b = v & 0x1F
            buf.append((b << 3) | (b >> 2))
            buf.append((g << 2) | (g >> 4))
            buf.append((r << 3) | (r >> 2))
            off += 2
        f.write(buf)
        f.write(padb)
    f.close()


def next_name():
    n = 0
    try:
        for name in os.listdir("/sd"):
            if isinstance(name, bytes):
                name = name.decode("utf-8")
            if name.startswith("photo_") and name.endswith(".bmp"):
                try:
                    k = int(name[6:9])
                    if k > n:
                        n = k
                except Exception:
                    pass
    except Exception:
        return None
    return "/sd/photo_%03d.bmp" % (n + 1)


def fan(img, steps):
    for s in range(steps + 1):
        screen.show_camera_img(img)
        ang0 = s * 0.5
        for k in range(6):
            a = ang0 + k * (2 * math.pi / 6)
            x = 120 + int(175 * math.cos(a))
            y = 160 + int(175 * math.sin(a))
            screen.draw_line(x0=120, y0=160, x1=x, y1=y, color=0x000000)
        screen.show_draw()


def shutter(img):
    screen.set_width(width=40)
    fan(img, 10)
    screen.show_bg(0x000000)
    screen.show_draw()
    time.sleep(0.08)
    fan(img, 10)
    screen.set_width(width=1)


btn_a = button(button.a)
btn_b = button(button.b)


def _noop():
    pass


for _b in (btn_a, btn_b):
    _b.event_pressed = _noop
    _b.event_released = _noop

a_prev = 0
b_prev = 0
b_start = 0
busy = False
img = None

while True:
    try:
        img = cam.camera_capture()
        screen.show_camera_img(img)
    except Exception as e:
        print("[CAM] preview err", e)

    a = btn_a.status()
    if a == 1 and a_prev == 0 and not busy and img is not None:
        busy = True
        try:
            shutter(img)
            path = next_name()
            if path is None:
                print("[CAM] no sd")
                screen.draw_text(text="NO SD", x=80, y=150, font_size=16, color=0xFF0000)
                screen.show_draw()
                time.sleep(0.8)
            else:
                bmp_save(path, img)
                try:
                    rf = open(path[:-4] + ".raw", "wb")
                    rf.write(img)
                    rf.close()
                except Exception as e:
                    print("[CAM] raw err", e)
                print("[CAM] saved", path)
                screen.draw_text(text="SAVED", x=80, y=150, font_size=16, color=0x00FF00)
                screen.show_draw()
                time.sleep(0.6)
        except Exception as e:
            print("[CAM] err", e)
        screen.clear()
        screen.show_bg(0x000000)
        screen.show_draw()
        busy = False
        time.sleep(0.2)
    a_prev = a

    b = btn_b.status()
    if b == 1 and b_prev == 0:
        b_start = time.ticks_ms()
    if b == 0 and b_prev == 1:
        if time.ticks_diff(time.ticks_ms(), b_start) >= 1200:
            print("[CAM] exit")
            sys.exit()
    b_prev = b
