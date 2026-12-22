"""The other end of a Kermit transfer, for the unattended test (tools/test86.py --suite kermit).

Enough of the protocol to send one file and receive one: S F D Z B packets, one-byte checksum, control prefix
'#', eight-bit data as it is (no parity). It talks to 86Box's serial port through a Windows named pipe, or to MAME's through
a TCP connection (SocketLine).
"""
import socket
import threading
import time

PIPE = r"\\.\pipe\mpm86-com%d"                    # COM1 or COM2
SOCKET = None                                       # set to a SocketLine: Pipe then uses it instead of a named pipe
HOLD = 10                                           # the data packet at which a silent host says nothing
SOH, CR = 1, 13


def tochar(n):
    return n + 32


def check(body):
    s = sum(body)
    return tochar((s + ((s & 192) >> 6)) & 63)


def packet(seq, kind, data=b""):
    body = bytes([tochar(len(data) + 3), tochar(seq % 64), ord(kind)]) + data
    return bytes([SOH]) + body + bytes([check(body), CR])


def encode(chunk):
    out = bytearray()
    for c in chunk:
        low = c & 127
        if low < 32 or low == 127:
            out += bytes([ord("#"), c ^ 64])
        elif low == ord("#"):
            out += bytes([ord("#"), c])
        else:
            out.append(c)
    return bytes(out)


def decode(data):
    out, i = bytearray(), 0
    while i < len(data):
        c = data[i]
        i += 1
        if c == ord("#") and i < len(data):
            c = data[i]
            i += 1
            if (c & 127) != ord("#"):
                c ^= 64
        out.append(c)
    return bytes(out)


# our send-init: 80-byte packets, 5 s timeout, no padding, CR, '#', no eighth-bit prefix, checksum type 1
PARAMS = bytes([tochar(80), tochar(5), tochar(0), 64, tochar(CR)]) + b"#N1"


class SocketLine:
    """The other end of MAME's serial port (`-rs232 null_modem -bitb socket.127.0.0.1:PORT`). MAME connects to us, so we
    listen on PORT. What arrives is kept for the test and, if CAPTURE names a file, written there too."""

    def __init__(self, capture=None):
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(1)
        self.port = self.srv.getsockname()[1]
        self.conn, self.rx, self.lock = None, bytearray(), threading.Lock()
        self.capture = open(capture, "wb") if capture else None
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            try:
                conn, _ = self.srv.accept()
            except OSError:
                return
            self.conn = conn
            while True:
                try:
                    data = conn.recv(4096)
                except OSError:
                    break
                if not data:
                    break
                with self.lock:
                    self.rx += data
                    if self.capture:
                        self.capture.write(data)
                        self.capture.flush()
            self.conn = None

    # the three calls of _winapi that Pipe makes, so a Pipe can run on either
    def PeekNamedPipe(self, h):
        with self.lock:
            return (len(self.rx),)

    def ReadFile(self, h, n):
        with self.lock:
            data, self.rx = bytes(self.rx[:n]), self.rx[n:]
        return (data,)

    def WriteFile(self, h, data):
        while self.conn is None:
            time.sleep(0.05)
        self.conn.sendall(data)


class Pipe:
    def __init__(self, stop, path=PIPE % 1):
        if SOCKET is not None:
            self.api, self.stop, self.buf, self.h = SOCKET, stop, bytearray(), SOCKET
            return
        import _winapi
        self.api, self.stop, self.buf = _winapi, stop, bytearray()
        while True:
            try:
                self.h = _winapi.CreateFile(path, _winapi.GENERIC_READ | _winapi.GENERIC_WRITE, 0, 0,
                                            _winapi.OPEN_EXISTING, 0, 0)
                return
            except OSError:
                self.wait(1)

    def wait(self, seconds):
        if self.stop.wait(seconds):
            raise TimeoutError("stopped")

    def write(self, data):
        self.api.WriteFile(self.h, data)

    def read_packet(self, timeout):
        """-> (seq, type, data) of the next good packet, or None after TIMEOUT seconds."""
        end = time.time() + timeout
        while True:
            at = self.buf.find(bytes([SOH]))
            if at >= 0 and len(self.buf) > at + 1:
                n = self.buf[at + 1] - 32
                if n >= 3 and len(self.buf) >= at + 2 + n:
                    body = bytes(self.buf[at + 1:at + 1 + n])
                    good = self.buf[at + 1 + n] == check(body)
                    del self.buf[:at + 2 + n if good else at + 1]
                    if good:
                        return body[1] - 32, chr(body[2]), body[3:]
                    continue
                if n < 3:
                    del self.buf[:at + 1]
                    continue
            if time.time() > end:
                return None
            if self.api.PeekNamedPipe(self.h)[0]:
                self.buf += self.api.ReadFile(self.h, self.api.PeekNamedPipe(self.h)[0])[0]
            else:
                self.wait(0.02)


def send_file(pipe, name, data, log, patience=300, timed=None):
    """TIMED (a dict): after data packet HOLD say nothing, and note when the PC speaks and what it says."""
    def exchange(seq, kind, body=b"", tries=10, timeout=5):
        for _ in range(tries):
            pipe.write(packet(seq, kind, body))
            got = pipe.read_packet(timeout)
            if got and got[1] == "Y" and got[0] == seq % 64:
                return
            if got and got[1] == "E":
                raise IOError("the PC sent an error: %r" % got[2])
            if got:
                log.append("sending: wanted Y %d, got %s %d" % (seq % 64, got[1], got[0]))
        raise IOError("no acknowledgement of packet %d (%s)" % (seq, kind))

    exchange(0, "S", PARAMS, tries=patience // 3, timeout=3)     # until the PC is in RECEIVE
    exchange(1, "F", name.encode())
    seq, at = 2, 0
    while at < len(data):
        n = 38                                                   # at most 76 characters when all are prefixed
        exchange(seq, "D", encode(data[at:at + n]))
        if timed is not None and seq == HOLD:
            start = time.time()
            got = pipe.read_packet(60)
            timed["nak"] = (time.time() - start, got and got[1], got and got[0])
        at += n
        seq += 1
    exchange(seq, "Z")
    exchange(seq + 1, "B")


def receive_file(pipe, log, patience=300, timed=None):
    """-> (name, contents) of the file the PC sends. TIMED (a dict): do not acknowledge data packet HOLD the first
    time, and note when the PC sends it again."""
    held = None
    name, data, expect = "", bytearray(), 0
    wait, silent = patience, 0
    while True:
        got = pipe.read_packet(wait)
        if not got:
            silent += 1
            if expect == 0 or silent > 5:
                raise IOError("nothing from the PC (expected packet %d)" % expect)
            log.append("receiving: silence, NAK %d" % (expect % 64))      # as a Kermit receiver does
            pipe.write(packet(expect, "N"))
            continue
        seq, kind, body = got
        wait, silent = 5, 0
        if seq != expect % 64:
            pipe.write(packet(seq, "Y", PARAMS if kind == "S" else b""))     # seen before: the Y was lost
            continue
        if kind == "E":
            raise IOError("the PC sent an error: %r" % body)
        if timed is not None and kind == "D" and expect == HOLD:
            if held is None:
                held, wait = time.time(), 60
                continue
            timed.setdefault("resend", (time.time() - held, kind, seq))
        pipe.write(packet(seq, "Y", PARAMS if kind == "S" else b""))
        expect += 1
        if kind == "F":
            name = body.decode("ascii", "replace")
        elif kind == "D":
            data += decode(body)
        elif kind == "B":
            return name, bytes(data)


def terminal(pipe, patience=120):
    """CONNECT: wait for the PC's user to type "to-host", then answer. -> what came."""
    got, end = bytearray(pipe.buf), time.time() + patience
    del pipe.buf[:]
    while b"to-host\r" not in got:
        if time.time() > end:
            return bytes(got)
        if pipe.api.PeekNamedPipe(pipe.h)[0]:
            got += pipe.api.ReadFile(pipe.h, pipe.api.PeekNamedPipe(pipe.h)[0])[0]
        else:
            pipe.wait(0.02)
    pipe.write(b"FROM-HOST\r\n")
    return bytes(got)


def test_data():
    """4096 bytes with every value in them, ^Z, XON and XOFF included."""
    return bytes((i * 7 + i // 256) & 255 for i in range(4096))


def run(stop, result, port=1, silent=False):
    """The whole exchange of the test; RESULT gets 'sent', 'name', 'received', 'typed', 'log' and 'error'."""
    log = result.setdefault("log", [])
    try:
        pipe = Pipe(stop, PIPE % port)
        timed = result if silent else None
        send_file(pipe, "UP.BIN", test_data(), log, timed=timed)
        result["sent"] = True
        result["name"], result["received"] = receive_file(pipe, log, timed=timed)
        if not silent:
            result["typed"] = terminal(pipe)
    except Exception as e:
        result["error"] = "%s: %s" % (type(e).__name__, e)
