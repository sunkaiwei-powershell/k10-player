# I2S 直写格式测试：依次尝试 5 种组合，听哪一段有声音
# 由 launcher 启动，screen 已初始化

import time
import array
from unihiker_k10 import screen, speaker

f = open("/t.wav", "rb")
h = f.read(44)
data = f.read(16000)
f.close()

print("[I2S] data", len(data))


def put(t, y, s=14):
    screen.draw_rect(x=0, y=y, w=240, h=20, bcolor=0xFFFFFF, fcolor=0xFFFFFF)
    screen.draw_text(text=t, x=8, y=y + 2, font_size=s, color=0x000000)
    screen.show_draw()


def try_play(tag, bits, extend, use_shift):
    put(tag, 40, 16)
    try:
        speaker.i2s.deinit()
    except Exception:
        pass
    try:
        if use_shift is None:
            speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=bits,
                             format=0, rate=16000, ibuf=20000)
        else:
            speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=bits,
                             format=0, rate=16000, ibuf=20000, shift=use_shift)
    except Exception as e:
        put("INIT ERR " + str(e)[:18], 60)
        time.sleep(1.2)
        return
    if extend:
        a = array.array("h")
        a.frombytes(data)
        dst = array.array("i", bytes(len(a) * 4))
        for i in range(len(a)):
            dst[i] = a[i] << 16
        buf = dst.tobytes()
    else:
        buf = data
    try:
        for _ in range(3):
            speaker.i2s.write(buf)
    except Exception as e:
        print("[I2S] write err", e)
    time.sleep(0.4)


screen.clear()
screen.show_bg(0xFFFFFF)
put("I2S TEST", 0, 16)
put("each 1.5s listen", 20, 14)

put("BASE play_tf_music", 80, 14)
try:
    speaker.play_tf_music("t.wav")
    print("[I2S] base ok")
except Exception as e:
    put("BASE ERR " + str(e)[:16], 100)
    print("[I2S] base err", e)
    time.sleep(1.5)

try_play("T1 b32 raw16", 32, False, None)
try_play("T2 b32 ext<<16", 32, True, None)
try_play("T3 b32 ext shift", 32, True, True)
try_play("T4 b16 raw16", 16, False, None)
try_play("T5 b16 shift", 16, False, True)

put("DONE all 5", 40, 16)
print("[I2S] test done")
