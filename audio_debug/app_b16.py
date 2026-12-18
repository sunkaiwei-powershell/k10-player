# 16 位 I2S 播放测试：直接播 SD 卡第一首 WAV，听速度是否正常
import os
import time
from unihiker_k10 import screen, speaker


def put(t, y, s=14):
    screen.draw_rect(x=0, y=y, w=240, h=20, bcolor=0xFFFFFF, fcolor=0xFFFFFF)
    screen.draw_text(text=t, x=8, y=y + 2, font_size=s, color=0x000000)
    screen.show_draw()


screen.clear()
screen.show_bg(0xFFFFFF)
put("B16 TEST", 0, 16)

d = "/sd/PLAY"
try:
    names = [n for n in os.listdir(d) if n.lower().endswith(".wav")]
    names.sort()
    p = d + "/" + names[0]
except Exception as e:
    p = None
    put("NO FILE " + str(e)[:16], 22, 14)

if p:
    put(p[-24:], 22, 14)
    f = open(p, "rb")
    h = f.read(44)
    rate = int.from_bytes(h[24:28], "little")
    bits = int.from_bytes(h[34:36], "little")
    chn = int.from_bytes(h[22:24], "little")
    put("rate=%d bits=%d ch=%d" % (rate, bits, chn), 44, 14)

    try:
        speaker.i2s.deinit()
    except Exception:
        pass
    speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=16, format=0,
                     rate=rate, ibuf=64000)

    put("PLAYING b16", 66, 16)
    n = 0
    while True:
        b = f.read(4096)
        if not b:
            break
        speaker.i2s.write(b)
        n += len(b)
        if n % 32000 < 4096:
            put("bytes %d" % n, 88, 14)
    f.close()
    put("DONE %d" % n, 66, 16)
    print("[B16] done", n)
