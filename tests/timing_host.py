"""The other end of the timing test (tools/test86.py --suite timing): notes when each byte the PC sends on COM1
arrives, with the host's clock, through 86Box's serial port (a Windows named pipe)."""
import os
import time

import kermit_host

COUNT = 8


def run(stop, result, port=1):
    """RESULT['stamps'] gets the arrival time (time.time()) of each byte; stops after COUNT of them."""
    stamps = result.setdefault("stamps", [])
    try:
        pipe = kermit_host.Pipe(stop, kermit_host.PIPE % port)
        while len(stamps) < COUNT:
            n = pipe.api.PeekNamedPipe(pipe.h)[0]
            if n:
                data = pipe.api.ReadFile(pipe.h, n)[0]
                stamps += [time.time()] * len(data)
            else:
                pipe.wait(0.01)
    except Exception as e:
        result["error"] = "%s: %s" % (type(e).__name__, e)


def watch(stop, result, path):
    """As run(), for PCE, whose serial line only writes to a file (PATH): a byte's arrival is when the file grows."""
    stamps = result.setdefault("stamps", [])
    while len(stamps) < COUNT and not stop.wait(0.01):
        try:
            n = os.path.getsize(path)
        except OSError:
            continue
        stamps += [time.time()] * (n - len(stamps))
