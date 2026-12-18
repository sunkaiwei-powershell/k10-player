import sys
import time
from unihiker_k10 import screen, button, rgb, temp_humi, light

FOCUS = 25 * 60
BREAK = 5 * 60


def put(text, x, y, size=14, color=0x000000):
    screen.draw_text(text=text, x=x, y=y, font_size=size, color=color)


def rect(x, y, w, h, color):
    screen.draw_rect(x=x, y=y, w=w, h=h, bcolor=color, fcolor=color)


mode = "FOCUS"
remain = FOCUS
running = False
cycles = 0
temp = 0.0
humi = 0.0
lux = 0
sensor_ms = 0
last = time.ticks_ms()
b_start = 0

btn_a = button(button.a)
btn_b = button(button.b)


def _noop():
    pass


for _b in (btn_a, btn_b):
    _b.event_pressed = _noop
    _b.event_released = _noop

a_prev = 0
b_prev = 0


def fmt(sec):
    if sec < 0:
        sec = 0
    return "%02d:%02d" % (int(sec) // 60, int(sec) % 60)


def phase_label():
    if mode == "FOCUS":
        return "FOCUS"
    return "BREAK"


def state_label():
    if running:
        return "RUN"
    if remain >= (FOCUS if mode == "FOCUS" else BREAK):
        return "READY"
    return "PAUSE"


def light_rgb():
    try:
        if not running:
            rgb.clear()
        elif mode == "FOCUS":
            rgb.write(0, R=255, G=0, B=0)
        else:
            rgb.write(0, R=0, G=255, B=0)
    except Exception:
        pass


def line(n, text, size=14, h=16, x=0):
    y = n * 16
    rect(0, y, 240, h, 0xFFFFFF)
    put(text, x, y, size)


# 静态部分只画一次
screen.clear()
screen.show_bg(0xFFFFFF)
put("POMODORO", 18, 2, 16)
put("A start/pause", 18, 9 * 16, 14)
put("B reset / hold exit", 18, 10 * 16, 14)
line(2, fmt(remain), 16, 20)
line(3, "%s  %s" % (phase_label(), state_label()))
line(5, "TEMP %.1f C" % temp)
line(6, "HUMI %.1f %%" % humi)
line(7, "LIGHT %d lx" % lux)
line(12, "cycles %d" % cycles)
screen.show_draw()

last_time = fmt(remain)
last_state = "%s  %s" % (phase_label(), state_label())
last_temp = "TEMP %.1f C" % temp
last_humi = "HUMI %.1f %%" % humi
last_light = "LIGHT %d lx" % lux
last_cycles = "cycles %d" % cycles

while True:
    now = time.ticks_ms()
    dt = time.ticks_diff(now, last)
    last = now

    if running:
        remain -= dt / 1000.0
        if remain <= 0:
            if mode == "FOCUS":
                cycles += 1
                mode = "BREAK"
                remain = BREAK
            else:
                mode = "FOCUS"
                remain = FOCUS
            running = False
            light_rgb()

    sensor_ms += dt
    if sensor_ms >= 2000:
        sensor_ms = 0
        try:
            temp = temp_humi.read_temp()
            humi = temp_humi.read_humi()
            lux = light.read()
        except Exception:
            pass

    a = btn_a.status()
    if a == 1 and a_prev == 0:
        running = not running
        light_rgb()
        time.sleep(0.05)
    a_prev = a

    b = btn_b.status()
    if b == 1 and b_prev == 0:
        b_start = time.ticks_ms()
    if b == 0 and b_prev == 1:
        held = time.ticks_diff(time.ticks_ms(), b_start)
        if held >= 1200:
            rgb.clear()
            sys.exit()
        remain = FOCUS if mode == "FOCUS" else BREAK
        running = False
        light_rgb()
        time.sleep(0.1)
    b_prev = b

    dirty = False
    t = fmt(remain)
    if t != last_time:
        last_time = t
        line(2, t, 16, 20)
        dirty = True

    s = "%s  %s" % (phase_label(), state_label())
    if s != last_state:
        last_state = s
        line(3, s)
        dirty = True

    t = "TEMP %.1f C" % temp
    if t != last_temp:
        last_temp = t
        line(5, t)
        dirty = True

    t = "HUMI %.1f %%" % humi
    if t != last_humi:
        last_humi = t
        line(6, t)
        dirty = True

    t = "LIGHT %d lx" % lux
    if t != last_light:
        last_light = t
        line(7, t)
        dirty = True

    t = "cycles %d" % cycles
    if t != last_cycles:
        last_cycles = t
        line(12, t)
        dirty = True

    if dirty:
        screen.show_draw()

    time.sleep(0.02)
