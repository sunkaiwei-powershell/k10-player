# TF 播放器 v3：只用外接件，不用板载 A/B
# 编码器：A->P0  B->P1  KEY->P4     红按钮 P2     蓝按钮 P3
# 浏览：旋转滚动  红=进入/播放  蓝=返回上级  长按红 3 秒退出
# 播放：旋转调音量  红=暂停/继续  蓝=下一曲  KEY=停止回列表  长按红 3 秒退出
# 音量靠软件缩放 PCM，不改硬件

import os
import sys
import time
import array
from k10_base import TF_card

AUDIO_EXT = (".wav",)
SKIP = ("System Volume Information",)
ROOT = b"/sd"

sd_ok = False
try:
    os.listdir(ROOT)
    sd_ok = True
except Exception:
    for _i in range(3):
        try:
            TF_card()
            sd_ok = True
            break
        except Exception:
            time.sleep(1)

from unihiker_k10 import screen, speaker, pin

ROW_H = 16
TOP = 3 * ROW_H
ROWS = 13
TEXT_X = 18
VOL_STEP = 2
CHUNK = 4096

ENC_A = pin(0, pull=1)
ENC_B = pin(1, pull=1)
ENC_KEY = pin(4, pull=1)
BTN_RED = pin(2, pull=1)
BTN_BLUE = pin(3, pull=1)

TRANS = {
    (3, 1): 1, (1, 0): 1, (0, 2): 1, (2, 3): 1,
    (3, 2): -1, (2, 0): -1, (0, 1): -1, (1, 3): -1,
}
DIV = 8
DB_MS = 3

est = (ENC_A.read_digital() << 1) | ENC_B.read_digital()
eacc = 0
elast = 0


def put(t, x, y, size=14, color=0x000000):
    screen.draw_text(text=t, x=x, y=y, font_size=size, color=color)


def rect(x, y, w, h, color):
    screen.draw_rect(x=x, y=y, w=w, h=h, bcolor=color, fcolor=color)


def row(i, t, size=14):
    rect(0, i * ROW_H, 240, ROW_H, 0xFFFFFF)
    put(t[:28], TEXT_X, i * ROW_H + 1, size)


def enc_step():
    global est, eacc, elast
    a = ENC_A.read_digital()
    b = ENC_B.read_digital()
    ns = (a << 1) | b
    n = 0
    if ns != est:
        d = TRANS.get((est, ns), 0)
        if d:
            now = time.ticks_ms()
            if time.ticks_diff(now, elast) >= DB_MS:
                eacc += d
                elast = now
                while eacc >= DIV:
                    eacc -= DIV
                    n += 1
                while eacc <= -DIV:
                    eacc += DIV
                    n -= 1
        est = ns
    return n


def disp_name(n, seq):
    if not isinstance(n, bytes):
        n = n.encode()
    try:
        s = n.decode("utf-8")
        for ch in s:
            if ord(ch) < 32 or ord(ch) > 126:
                raise ValueError
        return s
    except Exception:
        return "file%03d" % seq


def scan(path):
    dirs = []
    files = []
    seq = 0
    try:
        ents = list(os.ilistdir(path))
    except Exception:
        return dirs, files
    for e in ents:
        n = e[0]
        t = e[1]
        if not isinstance(n, bytes):
            n = n.encode()
        seq += 1
        d = disp_name(n, seq)
        if d in SKIP or d.startswith("."):
            continue
        if t == 0x4000:
            dirs.append((d, n))
        else:
            low = d.lower()
            for ext in AUDIO_EXT:
                if low.endswith(ext):
                    files.append((d, n))
                    break
    dirs.sort()
    files.sort()
    return dirs, files


def build(path):
    dirs, files = scan(path)
    items = []
    for d in dirs:
        items.append((d[0] + "/", d[1], True))
    for f in files:
        items.append((f[0], f[1], False))
    return items


def parent(path):
    p = path.rstrip(b"/")
    i = p.rfind(b"/")
    if i <= 0:
        return ROOT
    return p[:i]


cwd = ROOT
items = build(cwd) if sd_ok else []
sel = 0
start = 0
vol = 100
mode = "browse"
fwav = None
frate = 16000
paused = False
cur_name = ""


def path_text():
    try:
        s = cwd.decode("utf-8")
    except Exception:
        s = "/sd"
    if len(s) > 28:
        s = "..." + s[-25:]
    return s


def draw_cursor(i, on):
    y = TOP + i * ROW_H + 2
    rect(2, y, 10, 12, 0x0000FF if on else 0xFFFFFF)
    screen.show_draw()


def draw_browse():
    global mode
    mode = "browse"
    screen.clear()
    screen.show_bg(0xFFFFFF)
    put("TF PLAYER", TEXT_X, 2, 16)
    put(path_text(), TEXT_X, 20, 14)
    if not items:
        put("NO SD OR NO FILE", TEXT_X, TOP, 14)
    else:
        for i in range(ROWS):
            idx = start + i
            if idx >= len(items):
                break
            put(items[idx][0][:24], TEXT_X, TOP + i * ROW_H, 14)
        put("%d/%d" % (sel + 1, len(items)), TEXT_X, 16 * ROW_H, 14)
    put("VOL:%d" % vol, TEXT_X, 17 * ROW_H, 14)
    put("RED/KEY open  BLUE up", TEXT_X, 18 * ROW_H, 14)
    put("hold RED quit", TEXT_X, 19 * ROW_H, 14)
    screen.show_draw()
    if items:
        draw_cursor(sel - start, True)


def draw_play():
    global mode
    mode = "play"
    screen.clear()
    screen.show_bg(0xFFFFFF)
    put("PLAYING" if not paused else "PAUSED", TEXT_X, 2, 16)
    put(cur_name[:28], TEXT_X, 20, 14)
    row(2, "VOL:%d" % vol)
    row(3, "RED pause")
    row(4, "BLUE next")
    row(5, "KEY stop")
    row(6, "hold RED quit")
    screen.show_draw()


def set_i2s(rate):
    try:
        speaker.i2s.deinit()
    except Exception:
        pass
    speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=16, format=0,
                     rate=rate, ibuf=64000)


def open_wav(path):
    f = open(path, "rb")
    hdr = f.read(12)
    if len(hdr) < 12 or hdr[0:4] != b"RIFF" or hdr[8:12] != b"WAVE":
        f.close()
        return None
    rate = 16000
    chn = 1
    bits = 16
    while True:
        ch = f.read(8)
        if len(ch) < 8:
            f.close()
            return None
        cid = ch[0:4]
        sz = int.from_bytes(ch[4:8], "little")
        if cid == b"fmt ":
            fmt = f.read(sz)
            chn = int.from_bytes(fmt[2:4], "little")
            rate = int.from_bytes(fmt[4:8], "little")
            bits = int.from_bytes(fmt[14:16], "little")
            if sz & 1:
                f.read(1)
        elif cid == b"data":
            if chn != 1 or bits != 16:
                f.close()
                return None
            return f, rate
        else:
            f.read(sz + (sz & 1))


def stop_play(silent=True):
    global fwav, paused
    if fwav:
        try:
            fwav.close()
        except Exception:
            pass
        fwav = None
    paused = False
    if silent:
        try:
            speaker.i2s.deinit()
        except Exception:
            pass


def next_index(cur):
    i = cur
    for _ in range(len(items)):
        i = (i + 1) % len(items)
        if not items[i][2]:
            return i
    return cur


def play_item(idx):
    global fwav, frate, paused, cur_name, sel
    sel = idx
    name, raw, is_dir = items[idx]
    p = cwd + b"/" + raw
    try:
        r = open_wav(p.decode("utf-8"))
        if not r:
            print("[P] bad wav", name, p)
            return False
        stop_play()
        fwav, frate = r
        paused = False
        cur_name = name
        set_i2s(frate)
        print("[P] play", name, frate)
        draw_play()
        return True
    except Exception as e:
        print("[P] err", e)
        return False


def pump():
    global fwav
    if not fwav or paused:
        return
    d = fwav.read(CHUNK * 2)
    if not d:
        fwav.close()
        fwav = None
        nxt = next_index(sel)
        if nxt != sel:
            play_item(nxt)
        else:
            draw_browse()
        return
    if vol < 100:
        a = array.array("h")
        a.frombytes(d)
        v = vol
        for i in range(len(a)):
            a[i] = a[i] * v // 100
        d = a.tobytes()
    try:
        speaker.i2s.write(d)
    except Exception as e:
        print("[P] write err", e)
        stop_play()
        draw_browse()


def move_sel(n):
    global sel, start
    if not items:
        return
    old_start = start
    draw_cursor(sel - start, False)
    sel = (sel + n) % len(items)
    if sel < start:
        start = sel
    if sel >= start + ROWS:
        start = sel - ROWS + 1
    if start < 0:
        start = 0
    if start != old_start:
        draw_browse()
    else:
        draw_cursor(sel - start, True)
    print("[P] sel", items[sel][0])


def open_dir(idx):
    global cwd, items, sel, start
    name, raw, is_dir = items[idx]
    cwd = cwd + b"/" + raw
    items = build(cwd)
    sel = 0
    start = 0
    print("[P] dir", cwd)
    draw_browse()


def go_up():
    global cwd, items, sel, start
    if cwd == ROOT:
        return
    cwd = parent(cwd)
    items = build(cwd)
    sel = 0
    start = 0
    print("[P] up", cwd)
    draw_browse()


print("[P] items", len(items))
draw_browse()

red_prev = 0
red_t = 0
blue_prev = 0
key_prev = ENC_KEY.read_digital()

while True:
    n = enc_step()
    if n:
        if mode == "play":
            nv = vol + n * VOL_STEP
            if nv < 0:
                nv = 0
            if nv > 100:
                nv = 100
            if nv != vol:
                vol = nv
                row(2, "VOL:%d" % vol)
        else:
            move_sel(n)

    r = BTN_RED.read_digital()
    if r == 1:
        if red_prev == 0:
            red_t = time.ticks_ms()
        elif time.ticks_diff(time.ticks_ms(), red_t) > 3000:
            print("[P] long red quit")
            stop_play()
            raise SystemExit
    else:
        if red_prev == 1:
            held = time.ticks_diff(time.ticks_ms(), red_t)
            if held < 3000:
                if mode == "play":
                    paused = not paused
                    row(0, "PLAYING" if not paused else "PAUSED", 16)
                elif items:
                    if items[sel][2]:
                        open_dir(sel)
                    else:
                        play_item(sel)
        red_t = 0
    red_prev = r

    bl = BTN_BLUE.read_digital()
    if bl == 1 and blue_prev == 0:
        if mode == "play":
            play_item(next_index(sel))
        else:
            go_up()
        time.sleep(0.12)
    blue_prev = bl

    kk = ENC_KEY.read_digital()
    if kk == 0 and key_prev == 1:
        if mode == "play":
            stop_play()
            draw_browse()
        elif items:
            if items[sel][2]:
                open_dir(sel)
            else:
                play_item(sel)
        time.sleep(0.15)
    key_prev = kk

    pump()
    time.sleep(0.001)
