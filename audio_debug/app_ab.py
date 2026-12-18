# A/B 对比：同一段音频，A=32位（当前倍速），B=16位（应该正常）
import os
import time
from unihiker_k10 import screen, speaker


def put(t, y, s=14):
    screen.draw_rect(x=0, y=y, w=240, h=20, bcolor=0xFFFFFF, fcolor=0xFFFFFF)
    screen.draw_text(text=t, x=8, y=y + 2, font_size=s, color=0x000000)
    screen.show_draw()


screen.clear()
screen.show_bg(0xFFFFFF)
put("A/B SPEED TEST", 0, 16)

d = "/sd/PLAY"
try:
    names = sorted([n for n in os.listdir(d) if n.lower().endswith(".wav")])
except Exception as e:
    names = []
    put("NO DIR " + str(e)[:16], 22, 14)

if names:
    idx = 9 if len(names) > 9 else 0
    p = d + "/" + names[idx]
    put(p[-24:], 22, 14)

    f = open(p, "rb")
    h = f.read(44)
    rate = int.from_bytes(h[24:28], "little")
    bits = int.from_bytes(h[34:36], "little")
    chn = int.from_bytes(h[22:24], "little")
    put("rate=%d b=%d ch=%d" % (rate, bits, chn), 44, 14)
    f.seek(44)
    data = f.read(rate * 2 * 3)
    f.close()
    print("[AB] file", p, rate, bits, chn, len(data))

    try:
        speaker.i2s.deinit()
    except Exception:
        pass
    speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=32, format=0,
                     rate=rate, ibuf=64000)
    put("A: 32bit now", 66, 16)
    speaker.i2s.write(data)
    time.sleep(2.2)

    try:
        speaker.i2s.deinit()
    except Exception:
        pass
    speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=16, format=0,
                     rate=rate, ibuf=64000)
    put("B: 16bit now", 66, 16)
    speaker.i2s.write(data)
    time.sleep(4.0)

    put("DONE", 66, 16)
    print("[AB] done")
