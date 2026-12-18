# 编码器测试：EC11 模块
# GND -> GND    VCC(丝印5V) -> 3.3V    S1 -> P0    S2 -> P1    KEY -> P4
# 长按板载 B 1.2 秒退出
# DIR 只影响 STEP 的正负，方向反了改成 -1

import time
from unihiker_k10 import screen, button, pin

ROW = 16
X = 8
DIR = 1

if not hasattr(screen, "canvas"):
    screen.init(dir=2)

screen.clear()
screen.show_bg(0xFFFFFF)


def put(t, x, y, size=14, color=0x000000):
    screen.draw_text(text=t, x=x, y=y, font_size=size, color=color)


def row(i, t, size=14):
    y = i * ROW
    screen.draw_rect(x=0, y=y, w=240, h=ROW, bcolor=0xFFFFFF, fcolor=0xFFFFFF)
    put(t, X, y + 1, size)


def wlog(s):
    print("[ENC]", s)
    try:
        f = open("/enc_log.txt", "a")
        f.write(s + "\n")
        f.close()
    except Exception as e:
        print("[ENC] log err", e)


A = pin(0, pull=1)
B = pin(1, pull=1)
K = pin(4, pull=1)

# 合法相邻状态才计数，非法跳变（触点抖动）自动忽略
TRANS = {
    (3, 1): 1, (1, 0): 1, (0, 2): 1, (2, 3): 1,
    (3, 2): -1, (2, 0): -1, (0, 1): -1, (1, 3): -1,
}

a = A.read_digital()
b = B.read_digital()
k = K.read_digital()
st = (a << 1) | b
acc = 0
edge = 0
kcnt = 0
kraw = k
kstable = k
ktime = time.ticks_ms()

row(0, "ENCODER TEST", 16)
row(1, "A/P0:%d  B/P1:%d" % (a, b))
row(2, "KEY/P4:%d" % k)
row(3, "STEP:0")
row(4, "PULSE:0")
row(5, "EDGE:0")
row(6, "KEYCNT:0")
row(7, "--------")
row(8, "turn the knob")
row(9, "hold B quit")
screen.show_draw()

wlog("start a=%d b=%d k=%d" % (a, b, k))

btn_b = button(button.b)


def _noop():
    pass


btn_b.event_pressed = _noop
btn_b.event_released = _noop

bstart = 0
dirty = False

while True:
    a = A.read_digital()
    b = B.read_digital()
    k = K.read_digital()

    ns = (a << 1) | b
    if ns != st:
        edge += 1
        d = TRANS.get((st, ns), 0)
        if d:
            acc += DIR * d
        st = ns
        row(1, "A/P0:%d  B/P1:%d" % (a, b))
        row(3, "STEP:%d" % int(acc / 4))
        row(4, "PULSE:%d" % acc)
        row(5, "EDGE:%d" % edge)
        dirty = True

    # KEY 去抖：稳定 30ms 才认
    if k != kraw:
        kraw = k
        ktime = time.ticks_ms()
    elif k != kstable and time.ticks_diff(time.ticks_ms(), ktime) > 30:
        kstable = k
        if k == 0:
            kcnt += 1
            row(6, "KEYCNT:%d" % kcnt)
            wlog("KEY press n=%d" % kcnt)
        row(2, "KEY/P4:%d" % k)
        dirty = True

    if btn_b.status() == 1:
        if bstart == 0:
            bstart = time.ticks_ms()
        elif time.ticks_diff(time.ticks_ms(), bstart) > 1200:
            wlog("quit step=%d pulse=%d" % (int(acc / 4), acc))
            raise SystemExit
    else:
        bstart = 0

    if dirty:
        screen.show_draw()
        dirty = False

    time.sleep(0.002)
