import os
import sys
import time
from unihiker_k10 import screen, button

ROW_H = 16
TOP = 3 * ROW_H
ROWS = 14
TEXT_X = 18


def put(text, x, y, size=14, color=0x000000):
    screen.draw_text(text=text, x=x, y=y, font_size=size, color=color)


def rect(x, y, w, h, color):
    screen.draw_rect(x=x, y=y, w=w, h=h, bcolor=color, fcolor=color)


def scan():
    names = []
    try:
        for n in os.listdir("/sd"):
            if isinstance(n, bytes):
                try:
                    n = n.decode("utf-8")
                except Exception:
                    continue
            if n.startswith("photo_") and n.endswith(".bmp"):
                names.append(n)
    except Exception as e:
        print("[PHOTO] scan err", e)
    names.sort()
    return names


photos = scan()
sel = 0
start = 0
status = "A next  B view"


def draw_cursor(i, on):
    y = TOP + i * ROW_H + 2
    rect(2, y, 10, 12, 0x0000FF if on else 0xFFFFFF)


def draw_list():
    screen.clear()
    screen.show_bg(0xFFFFFF)
    put("PHOTOS", TEXT_X, 2, 16)
    put("%d photos" % len(photos), TEXT_X, 20, 14)
    if not photos:
        put("NO PHOTO", TEXT_X, TOP, 14)
    else:
        for i in range(ROWS):
            idx = start + i
            if idx >= len(photos):
                break
            put(photos[idx][:24], TEXT_X, TOP + i * ROW_H, 14)
        put("%d/%d" % (sel + 1, len(photos)), TEXT_X, 18 * ROW_H, 14)
    put(status, TEXT_X, 19 * ROW_H, 14)
    screen.show_draw()
    if photos:
        draw_cursor(sel - start, True)
        screen.show_draw()


def load_photo(path):
    f = open(path, "rb")
    h = f.read(54)
    off = int.from_bytes(h[10:14], "little")
    w = int.from_bytes(h[18:22], "little")
    ht = int.from_bytes(h[22:26], "little")
    bits = int.from_bytes(h[28:30], "little")
    f.seek(off)
    if bits == 24:
        row = w * 3
        pad = (4 - row % 4) % 4
        d = f.read((row + pad) * ht)
        f.close()
        out = bytearray(w * ht * 2)
        for y in range(ht):
            src = (ht - 1 - y) * (row + pad)
            dst = y * w * 2
            for x in range(w):
                b = d[src]
                g = d[src + 1]
                r = d[src + 2]
                v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
                out[dst] = v & 0xFF
                out[dst + 1] = v >> 8
                src += 3
                dst += 2
        return out
    data = f.read(w * ht * 2)
    f.close()
    row = w * 2
    out = bytearray(len(data))
    for y in range(ht):
        s = (ht - 1 - y) * row
        out[y * row:(y + 1) * row] = data[s:s + row]
    return out


def show_photo(i):
    name = photos[i]
    screen.clear()
    screen.show_bg(0x000000)
    screen.draw_text(text="LOADING...", x=60, y=150, font_size=16, color=0xFFFFFF)
    screen.show_draw()
    raw = "/sd/" + name[:-4] + ".raw"
    try:
        f = open(raw, "rb")
        data = f.read()
        f.close()
        screen.clear()
        screen.show_camera_img(data)
        print("[PHOTO] show raw", name)
        return
    except Exception:
        pass
    try:
        data = load_photo("/sd/" + name)
        screen.clear()
        screen.show_camera_img(data)
        print("[PHOTO] show bmp", name)
    except Exception as e:
        print("[PHOTO] err", e)


print("[PHOTO] photos", len(photos))
draw_list()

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
mode = "LIST"

while True:
    a = btn_a.status()
    if a == 1 and a_prev == 0:
        if mode == "LIST":
            if photos:
                old_start = start
                draw_cursor(sel - start, False)
                sel = (sel + 1) % len(photos)
                start = 0
                if sel >= ROWS:
                    start = sel - ROWS + 1
                if start != old_start:
                    draw_list()
                else:
                    draw_cursor(sel - start, True)
                    screen.show_draw()
        else:
            if photos:
                sel = (sel + 1) % len(photos)
                show_photo(sel)
        time.sleep(0.08)
    a_prev = a

    b = btn_b.status()
    if b == 1 and b_prev == 0:
        b_start = time.ticks_ms()
    if b == 0 and b_prev == 1:
        held = time.ticks_diff(time.ticks_ms(), b_start)
        if held >= 1200:
            print("[PHOTO] exit")
            sys.exit()
        if mode == "LIST":
            if photos:
                show_photo(sel)
                mode = "VIEW"
        else:
            mode = "LIST"
            draw_list()
        time.sleep(0.1)
    b_prev = b

    time.sleep(0.02)
