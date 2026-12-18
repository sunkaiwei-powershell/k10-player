import sys
import time
from k10_repl import K10

local = sys.argv[1]
remote = sys.argv[2]
src = open(local, "rb").read()
print("LEN", len(src), flush=True)

k = K10()
print("OPEN", flush=True)
time.sleep(0.8)

ready = False
for rnd in range(10):
    for _ in range(12):
        try:
            k.s.write(b"\x03")
        except Exception:
            pass
        time.sleep(0.04)
    time.sleep(0.2)
    try:
        d = k.s.read(32768)
    except Exception:
        d = b""
    if b">>>" in d:
        ready = True
        break
print("REPL", ready, flush=True)

try:
    k.s.write(("f=open(%r,'wb')\r\n" % remote).encode())
    time.sleep(0.3)
    n = 0
    for i in range(0, len(src), 160):
        chunk = src[i:i + 160]
        for attempt in range(3):
            try:
                k.s.write(("f.write(%r)\r\n" % chunk).encode())
                break
            except Exception as e:
                print("retry", n, e, flush=True)
                time.sleep(0.2)
        time.sleep(0.05)
        n += 1
    k.s.write(b"f.close()\r\n")
    time.sleep(0.5)
    k.s.write(("import os; print('SIZE', os.stat(%r)[6])\r\n" % remote).encode())
    buf = b""
    t0 = time.time()
    while time.time() - t0 < 10:
        try:
            buf += k.s.read(16384)
        except Exception:
            pass
        if b"SIZE " in buf:
            break
        time.sleep(0.1)
    print("OUT", repr(buf[-120:]), flush=True)
except Exception as e:
    print("ERR", e, flush=True)
k.close()
print("DONE", flush=True)
