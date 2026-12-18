import time
import serial
from serial.serialwin32 import Serial as _WinSerial

# 屏蔽 pyserial 打开端口时自动拉 DTR/RTS：热复位会让 K10 卡在屏幕驱动里
_WinSerial._update_rts_state = lambda self: None
_WinSerial._update_dtr_state = lambda self: None

PORT = "COM9"


class K10:
    def __init__(self, port=PORT):
        self.s = serial.Serial(port, 115200, timeout=0.2, write_timeout=2)
        time.sleep(0.5)

    def read(self, seconds=1.0, quiet=0.3):
        end = time.time() + seconds
        out = b""
        last = time.time()
        while time.time() < end:
            chunk = self.s.read(4096)
            if chunk:
                out += chunk
                last = time.time()
            else:
                if out and time.time() - last > quiet:
                    break
                time.sleep(0.03)
        return out.decode("utf-8", "replace")

    def interrupt(self):
        self.s.write(b"\r\n\x03\x03\r\n")
        time.sleep(0.5)
        return self.read(1.0)

    def exec(self, code, wait=2.0):
        self.s.write(("exec(%r)\r\n" % code).encode())
        time.sleep(0.2)
        return self.read(wait)

    def reset(self, wait=3.0):
        self.s.write(b"import machine; machine.soft_reset()\r\n")
        time.sleep(0.5)
        return self.read(wait)

    def close(self):
        self.s.close()
