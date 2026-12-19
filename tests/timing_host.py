"""The other end of the timing test (tools/test86.py --suite timing): notes when each byte the PC sends on COM1
arrives, with the host's clock, through 86Box's serial port (a Windows named pipe) or PCE's (a file)."""
import os
import time

import kermit_host

COUNT = 8


def _stamp(stop, result, new_bytes):
    """RESULT['stamps'] gets the arrival time (time.time()) of each byte; stops after COUNT of them or when STOP is
    set. NEW_BYTES() says how many bytes have arrived since it was last called."""
    stamps = result.setdefault("stamps", [])
    while len(stamps) < COUNT and not stop.wait(0.01):
        stamps += [time.time()] * new_bytes()


def run(stop, result, port=1):
    """Stamps the bytes of 86Box's serial pipe."""
    try:
        pipe = kermit_host.Pipe(stop, kermit_host.PIPE % port)

        def new_bytes():
            n = pipe.api.PeekNamedPipe(pipe.h)[0]
            return len(pipe.api.ReadFile(pipe.h, n)[0]) if n else 0
        _stamp(stop, result, new_bytes)
    except Exception as e:
        result["error"] = "%s: %s" % (type(e).__name__, e)


def watch(stop, result, path):
    """As run(), for PCE, whose serial line only writes to a file (PATH): a byte's arrival is when the file grows."""
    seen = [0]

    def new_bytes():
        try:
            n = os.path.getsize(path)
        except OSError:
            return 0
        grown, seen[0] = n - seen[0], n
        return grown
    _stamp(stop, result, new_bytes)
