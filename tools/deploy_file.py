import sys
import time
from k10_repl import K10

local = sys.argv[1]
remote = sys.argv[2] if len(sys.argv) > 2 else "/" + local

src = open(local, encoding="utf-8").read()
print("SRC", len(src), flush=True)

k = K10()
k.s.write_timeout = 2
print("OPEN", flush=True)
time.sleep(4)

ready = False
for rnd in range(12):
    for i in range(10):
        try:
            k.s.write(b"\x03")
        except Exception:
            pass
        time.sleep(0.05)
    time.sleep(0.15)
    try:
        d = k.s.read(16384)
    except Exception:
        d = b""
    if b">>>" in d:
        ready = True
        break
print("REPL", ready, flush=True)

try:
    k.s.write(("f=open(%r,'w')\r\n" % remote).encode())
    time.sleep(0.3)
    for i in range(0, len(src), 160):
        chunk = src[i:i + 160]
        for attempt in range(3):
            try:
                k.s.write(("f.write(%r)\r\n" % chunk).encode())
                break
            except Exception as e:
                print("retry", attempt, e, flush=True)
                time.sleep(0.3)
        time.sleep(0.12)
    k.s.write(b"f.close()\r\n")
    time.sleep(0.5)
    k.s.write(("import os; print('SIZE', os.stat(%r)[6])\r\n" % remote).encode())
    buf = ""
    t0 = time.time()
    while time.time() - t0 < 8:
        try:
            buf += k.s.read(16384).decode("utf-8", "replace")
        except Exception:
            pass
        if "SIZE " in buf:
            break
        time.sleep(0.1)
    print("OUT:", buf[-300:], flush=True)
except Exception as e:
    print("ERR", e, flush=True)

k.close()
print("DONE", flush=True)
