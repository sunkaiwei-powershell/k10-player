import esp
import gc
import os
import random
import sys
import time
import machine
from unihiker_k10 import screen, button

W = 240
H = 320
SIZE = W * H * 2
LOG = "/sd/bench_log.txt"

lines = []
live_lines = []
cur_line = 0
top = 0


def term(s, pause=0.03):
    global cur_line
    line = s[:32]
    live_lines.append(line)
    if cur_line < 19:
        screen.draw_text(text=line, line=cur_line, font_size=14, color=0x000000)
        screen.show_draw()
        cur_line += 1
    else:
        screen.clear()
        screen.show_bg(0xFFFFFF)
        n = len(live_lines)
        start = n - 19
        for i in range(19):
            screen.draw_text(text=live_lines[start + i], line=i, font_size=14, color=0x000000)
        screen.show_draw()
    if pause:
        time.sleep(pause)


def log(s):
    print(s)
    lines.append(s)
    term(s)


def us():
    return time.ticks_us()


def dt(t0):
    return time.ticks_diff(time.ticks_us(), t0)


def mat_mul(a, b, n):
    c = [[0] * n for _ in range(n)]
    for i in range(n):
        for k in range(n):
            aik = a[i][k]
            for j in range(n):
                c[i][j] += aik * b[k][j]
    return c


def mat_add(a, b):
    n = len(a)
    return [[a[i][j] + b[i][j] for j in range(n)] for i in range(n)]


def mat_sub(a, b):
    n = len(a)
    return [[a[i][j] - b[i][j] for j in range(n)] for i in range(n)]


def strassen(a, b):
    n = len(a)
    if n <= 8:
        return mat_mul(a, b, n)
    h = n // 2
    a11 = [[a[i][j] for j in range(h)] for i in range(h)]
    a12 = [[a[i][j + h] for j in range(h)] for i in range(h)]
    a21 = [[a[i + h][j] for j in range(h)] for i in range(h)]
    a22 = [[a[i + h][j + h] for j in range(h)] for i in range(h)]
    b11 = [[b[i][j] for j in range(h)] for i in range(h)]
    b12 = [[b[i][j + h] for j in range(h)] for i in range(h)]
    b21 = [[b[i + h][j] for j in range(h)] for i in range(h)]
    b22 = [[b[i + h][j + h] for j in range(h)] for i in range(h)]
    m1 = strassen(mat_add(a11, a22), mat_add(b11, b22))
    m2 = strassen(mat_add(a21, a22), b11)
    m3 = strassen(a11, mat_sub(b12, b22))
    m4 = strassen(a22, mat_sub(b21, b11))
    m5 = strassen(mat_add(a11, a12), b22)
    m6 = strassen(mat_sub(a21, a11), mat_add(b11, b12))
    m7 = strassen(mat_sub(a12, a22), mat_add(b21, b22))
    c11 = mat_add(mat_sub(mat_add(m1, m4), m5), m7)
    c12 = mat_add(m3, m5)
    c21 = mat_add(m2, m4)
    c22 = mat_add(mat_sub(mat_add(m1, m3), m2), m6)
    c = []
    for i in range(h):
        c.append(c11[i] + c12[i])
    for i in range(h):
        c.append(c21[i] + c22[i])
    return c


def fmt_mat(m):
    out = []
    for row in m:
        out.append(" ".join("%3d" % v for v in row))
    return out


def live_example(n):
    a = [[random.randint(0, 9) for _ in range(n)] for _ in range(n)]
    b = [[random.randint(0, 9) for _ in range(n)] for _ in range(n)]
    c = mat_mul(a, b, n)
    term("MAT %dx%d" % (n, n), 0.05)
    if n <= 8:
        term("A:", 0.02)
        for s in fmt_mat(a):
            term(s, 0.03)
        term("B:", 0.02)
        for s in fmt_mat(b):
            term(s, 0.03)
        term("PROCESS first 4:", 0.02)
        cnt = 0
        for i in range(n):
            for j in range(n):
                if cnt >= 4:
                    break
                if n <= 4:
                    parts = ["%d*%d" % (a[i][k], b[k][j]) for k in range(n)]
                else:
                    parts = ["%d*%d" % (a[i][k], b[k][j]) for k in range(3)] + [".."]
                term("C%d%d %s=%d" % (i, j, "+".join(parts), c[i][j]), 0.04)
                cnt += 1
            if cnt >= 4:
                break
    else:
        term("size big, skip dump", 0.04)


def bench_mem():
    gc.collect()
    log("MEM free=%dKB alloc=%dKB" % (gc.mem_free() // 1024, gc.mem_alloc() // 1024))
    log("CPU %dMHz FLASH %dMB" % (machine.freq() // 1000000, esp.flash_size() // 1048576))
    t0 = us()
    for _ in range(50):
        x = bytearray(65536)
    d = dt(t0)
    log("ALLOC 64KB x50: %.1f MB/s" % (50 * 65536 / d))
    src = bytearray(4096)
    dst = bytearray(4096)
    t0 = us()
    for _ in range(256):
        dst[:] = src
    d = dt(t0)
    log("COPY small 4KB x256: %.1f MB/s" % (256 * 4096 / d))
    src = bytearray(262144)
    dst = bytearray(262144)
    t0 = us()
    for _ in range(4):
        dst[:] = src
    d = dt(t0)
    log("COPY large 256KB x4: %.1f MB/s" % (4 * 262144 / d))


def bench_matrix(n, iters, dump=False):
    a = [[random.random() for _ in range(n)] for _ in range(n)]
    b = [[random.random() for _ in range(n)] for _ in range(n)]
    t0 = us()
    for _ in range(iters):
        c = [[0.0] * n for _ in range(n)]
        for i in range(n):
            ci = c[i]
            ai = a[i]
            for k in range(n):
                aik = ai[k]
                bk = b[k]
                for j in range(n):
                    ci[j] += aik * bk[j]
        if dump:
            for row in c:
                term(" ".join("%4.0f" % v for v in row), 0)
    d = dt(t0)
    ops = 2.0 * (n ** 3) * iters
    log("MAT %dx%d x%d: %.1fms %.2f MOPS" % (n, n, iters, d / 1000.0, ops / d))


def bench_strassen(n, iters):
    a = [[random.random() for _ in range(n)] for _ in range(n)]
    b = [[random.random() for _ in range(n)] for _ in range(n)]
    t0 = us()
    for _ in range(iters):
        c = strassen(a, b)
    d = dt(t0)
    log("STR %dx%d x%d: %.1fms %.1fms/op" % (n, n, iters, d / 1000.0, d / 1000.0 / iters))


def bench_vector():
    n = 100000
    a = [float(i % 100) for i in range(n)]
    b = [float((i * 7) % 100) for i in range(n)]
    c = [0.0] * n
    t0 = us()
    for i in range(n):
        c[i] = a[i] * b[i] + a[i]
    d = dt(t0)
    log("VEC madd %d: %.1fms %.2f MOPS" % (n, d / 1000.0, 2.0 * n / d))
    t0 = us()
    s = 0.0
    for i in range(n):
        s += a[i] * b[i]
    d = dt(t0)
    log("VEC dot %d: %.1fms %.2f MOPS" % (n, d / 1000.0, 2.0 * n / d))
    log("NOTE SIMD not exposed in MicroPython")


def bench_tf():
    try:
        buf = bytearray(4096)
        total = 262144
        t0 = us()
        f = open("/sd/bench_tmp.bin", "wb")
        for _ in range(total // 4096):
            f.write(buf)
        f.close()
        d = dt(t0)
        log("TF WRITE 256KB: %.2f MB/s" % (total / d))
        t0 = us()
        f = open("/sd/bench_tmp.bin", "rb")
        n = 0
        while True:
            dta = f.read(4096)
            if not dta:
                break
            n += len(dta)
        f.close()
        d = dt(t0)
        log("TF READ %dKB: %.2f MB/s" % (n // 1024, n / d))
        os.remove("/sd/bench_tmp.bin")
    except Exception as e:
        log("TF ERR " + repr(e))


def color565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def solid_frame(c):
    return (c.to_bytes(2, "little") * W) * H


def make_pack():
    cols = ((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (0, 255, 255))
    frames = []
    for c in cols:
        frames.append(solid_frame(color565(c[0], c[1], c[2])))
    ok = 0
    try:
        os.mkdir("/sd/render_pack")
    except Exception:
        pass
    for i in range(len(frames)):
        try:
            f = open("/sd/render_pack/frame_%d.raw" % i, "wb")
            f.write(frames[i])
            f.close()
            ok += 1
        except Exception:
            pass
    log("PACK %d/5 frames %dKB" % (ok, len(frames) * SIZE // 1024))
    return frames


def bench_render(frames):
    n = 0
    t0 = us()
    for _ in range(10):
        for fr in frames:
            screen.show_camera_img(fr)
            n += 1
    d = dt(t0)
    log("RENDER RAM: %d frames %.1fs %.1f FPS" % (n, d / 1000000.0, n * 1000000.0 / d))
    n = 0
    t0 = us()
    try:
        for _ in range(2):
            for i in range(len(frames)):
                f = open("/sd/render_pack/frame_%d.raw" % i, "rb")
                dta = f.read()
                f.close()
                screen.show_camera_img(dta)
                n += 1
        d = dt(t0)
        log("RENDER TF: %d frames %.1fs %.1f FPS" % (n, d / 1000000.0, n * 1000000.0 / d))
    except Exception as e:
        log("RENDER TF ERR " + repr(e))


def run_all():
    global lines, top, live_lines, cur_line
    lines = []
    live_lines = []
    cur_line = 0
    top = 0
    screen.clear()
    screen.show_bg(0xFFFFFF)
    screen.show_draw()
    log("K10 BENCH")
    bench_mem()
    live_example(8)
    bench_matrix(8, 300, True)
    live_example(16)
    bench_matrix(16, 80)
    live_example(32)
    bench_matrix(32, 20)
    bench_strassen(8, 200)
    bench_strassen(16, 40)
    bench_strassen(32, 4)
    bench_vector()
    bench_tf()
    frames = make_pack()
    if frames:
        bench_render(frames)
    log("NOTE no GPU; render=LCD blit")
    log("NOTE cache stats unavailable")
    try:
        f = open(LOG, "w")
        for s in lines:
            f.write(s + "\n")
        f.close()
        log("LOG saved " + LOG)
    except Exception as e:
        log("LOG ERR " + repr(e))


def draw():
    screen.clear()
    screen.show_bg(0xFFFFFF)
    for i in range(18):
        idx = top + i
        if idx >= len(lines):
            break
        screen.draw_text(text=lines[idx][:32], line=i, font_size=14, color=0x000000)
    screen.draw_text(text="A up  B down  hold B=exit", line=19, font_size=14, color=0x000000)
    screen.show_draw()


btn_a = button(button.a)
btn_b = button(button.b)


def _noop():
    pass


for _b in (btn_a, btn_b):
    _b.event_pressed = _noop
    _b.event_released = _noop

run_all()
draw()

a_prev = 0
b_prev = 0
b_start = 0
taps = []

while True:
    a = btn_a.status()
    if a == 1 and a_prev == 0:
        if top > 0:
            top -= 1
            draw()
        time.sleep(0.05)
    a_prev = a

    b = btn_b.status()
    if b == 1 and b_prev == 0:
        b_start = time.ticks_ms()
    if b == 0 and b_prev == 1:
        held = time.ticks_diff(time.ticks_ms(), b_start)
        if held >= 1200:
            print("[BENCH] exit")
            sys.exit()
        now = time.ticks_ms()
        taps = [t for t in taps if time.ticks_diff(now, t) < 900]
        taps.append(now)
        if len(taps) >= 3:
            taps = []
            run_all()
            draw()
        else:
            if top < max(0, len(lines) - 18):
                top += 1
                draw()
        time.sleep(0.05)
    b_prev = b

    time.sleep(0.02)
