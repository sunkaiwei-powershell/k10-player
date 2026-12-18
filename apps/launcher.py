import os
import sys
import time

# 先挂载 TF 卡（必须早于屏幕初始化），失败也不影响菜单
for _i in range(5):
    try:
        os.listdir("/sd")
        break
    except Exception:
        pass
    try:
        from k10_base import TF_card
        TF_card()
        break
    except Exception:
        time.sleep(0.5)

from unihiker_k10 import screen, button

screen.init(dir=2)

ROW_H = 16
TOP = 2 * ROW_H
TEXT_X = 18


def put(text, x, y, size=14, color=0x000000):
    screen.draw_text(text=text, x=x, y=y, font_size=size, color=color)


def rect(x, y, w, h, color):
    screen.draw_rect(x=x, y=y, w=w, h=h, bcolor=color, fcolor=color)


def scan_apps():
    names = []
    try:
        for n in os.listdir("/"):
            if isinstance(n, bytes):
                try:
                    n = n.decode("utf-8")
                except Exception:
                    continue
            if n.startswith("app_") and n.endswith(".py"):
                names.append(n)
    except Exception as e:
        print("[LAUNCH] scan err", e)
    names.sort()
    return names


def title(n):
    return n[4:-3]


apps = scan_apps()
sel = 0


def draw_static():
    screen.clear()
    screen.show_bg(0xFFFFFF)
    put("SELECT APP", TEXT_X, 2, 16)
    if not apps:
        put("NO APP FOUND", TEXT_X, TOP, 14)
    else:
        for i in range(min(len(apps), 15)):
            put(title(apps[i])[:18], TEXT_X, TOP + i * ROW_H, 14)
    put("A next  B run", TEXT_X, 19 * ROW_H, 14)
    screen.show_draw()


def draw_cursor(i, on):
    y = TOP + i * ROW_H + 2
    rect(2, y, 10, 12, 0x0000FF if on else 0xFFFFFF)


print("[LAUNCH] apps:", apps)
draw_static()
if apps:
    draw_cursor(sel, True)
    screen.show_draw()

btn_a = button(button.a)
btn_b = button(button.b)


def _noop():
    pass


for _b in (btn_a, btn_b):
    _b.event_pressed = _noop
    _b.event_released = _noop

a_prev = 0
b_prev = 0

while True:
    a = btn_a.status()
    if a == 1 and a_prev == 0:
        if apps:
            draw_cursor(sel, False)
            sel = (sel + 1) % len(apps)
            draw_cursor(sel, True)
            screen.show_draw()
            print("[LAUNCH] sel", apps[sel])
        time.sleep(0.12)
    a_prev = a

    b = btn_b.status()
    if b == 1 and b_prev == 0:
        if apps:
            name = apps[sel]
            print("[LAUNCH] run", name)
            try:
                src = open("/" + name).read()
                exec(src, {"__name__": "__main__"})
            except SystemExit:
                pass
            except Exception as e:
                print("[LAUNCH] error", e)
                rect(0, 19 * ROW_H, 240, 16, 0xFFFFFF)
                put(("error: " + str(e))[:28], TEXT_X, 19 * ROW_H, 14)
                screen.show_draw()
                time.sleep(1.5)
            # 等按键松开，避免退出瞬间的按键被菜单当成新的操作
            while btn_a.status() == 1 or btn_b.status() == 1:
                time.sleep(0.05)
            a_prev = 0
            b_prev = 0
            draw_static()
            if apps:
                draw_cursor(sel, True)
                screen.show_draw()
            time.sleep(0.2)
    b_prev = b

    time.sleep(0.02)
