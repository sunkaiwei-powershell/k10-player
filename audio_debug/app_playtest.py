# 测试音播放：/test.wav 440Hz 2秒，最大音量，16bit 数据直写（等同 T1）
import time
from unihiker_k10 import screen, speaker


def put(t, y, s=14):
    screen.draw_rect(x=0, y=y, w=240, h=20, bcolor=0xFFFFFF, fcolor=0xFFFFFF)
    screen.draw_text(text=t, x=8, y=y + 2, font_size=s, color=0x000000)
    screen.show_draw()


screen.clear()
screen.show_bg(0xFFFFFF)
put("PLAY TEST", 0, 16)
put("vol 100 no scale", 22, 14)
put("loading...", 50, 14)

f = open("/test.wav", "rb")
f.seek(44)
data = f.read()
f.close()
put("len %d" % len(data), 70, 14)

try:
    speaker.i2s.deinit()
except Exception:
    pass
speaker.i2s.init(sck=0, ws=38, sd=45, mode=2, bits=32, format=0,
                 rate=16000, ibuf=20000)

for k in range(3):
    put("PLAY %d/3" % (k + 1), 50, 16)
    speaker.i2s.write(data)
    time.sleep(0.4)

put("DONE", 50, 16)
print("[TEST] done", len(data))
