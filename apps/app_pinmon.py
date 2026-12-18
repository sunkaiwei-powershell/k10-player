# 引脚监视：P0/P1 编码器相  P2 红按钮  P3 蓝按钮  P4 编码器按键
# 长按板载 B 1.5 秒退出，或 300 秒自动退出
# 由 launcher 启动，屏幕已由 launcher 初始化，这里不再 init

import sys
import time
from unihiker_k10 import screen, pin, button

ROW = 16
X = 8

ENC_A = pin(0, pull=1)
ENC_B = pin(1, pull=1)
RED = pin(2, pull=1)
BLUE = pin(3, pull=1)
KEY = pin(4, pull=1)

plist = (ENC_A, ENC_B, RED, BLUE, KEY)
vals = [p.read_digital() for p in plist]
cnts = [0, 0, 0, 0, 0]


def put(t, x, y, size=14, color=0x000000):
    screen.draw_text(text=t, x=x, y=y, font_size=size, color=color)


def rect(x, y, w, h, color):
    screen.draw_rect(x=x, y=y, w=w, h=h, bcolor=color, fcolor=color)


def line(i, t, size=14):
    rect(0, i * ROW, 240, ROW, 0xFFFFFF)
    put(t, X, i * ROW + 1, size)


def fmt(v):
    return " ".join(str(x) for x in v)


screen.clear()
screen.show_bg(0xFFFFFF)
line(0, "PIN MONITOR", 16)
line(1, "P0 P1 P2 P3 P4")
line(2, fmt(vals))
line(3, "CHG")
line(4, fmt(cnts))
line(5, "P2=RED P3=BLUE")
line(6, "P4=ENC KEY")
screen.show_draw()

print("[MON] start", vals)

btn_b = button(button.b)


def _noop():
    pass


btn_b.event_pressed = _noop
btn_b.event_released = _noop

t0 = time.time()
bst = 0

while time.time() - t0 < 300:
    changed = False
    for i in range(5):
        v = plist[i].read_digital()
        if v != vals[i]:
            vals[i] = v
            cnts[i] += 1
            changed = True
    if changed:
        line(2, fmt(vals))
        line(4, fmt(cnts))
        screen.show_draw()

    if btn_b.status() == 1:
        if bst == 0:
            bst = time.time()
        elif time.time() - bst > 1.5:
            print("[MON] quit")
            raise SystemExit
    else:
        bst = 0

    time.sleep(0.02)

print("[MON] timeout")
