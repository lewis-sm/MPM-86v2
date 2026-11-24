#!/usr/bin/env python3
"""Convert a TeleDisk (.td0; 'TD' plain or 'td' advanced-compression) image to a raw sector image.
Usage: td0_to_img.py in.td0 out.img   (sectors ordered by cylinder, head, sector id)"""
import struct, sys


def lzhuf_decode(src):
    """TeleDisk 'td' advanced compression: LZSS + adaptive Huffman (Okumura LZHUF)."""
    N, F, TH = 4096, 60, 2
    NC = 256 - TH + F
    T = NC * 2 - 1
    R = T - 1
    MAXF = 0x8000
    d_len, d_code = [], []
    code = 0
    for ln, cnt in ((3, 32), (4, 48), (5, 64), (6, 48), (7, 48), (8, 16)):
        per = 1 << (8 - ln)
        for _ in range(cnt // per):
            d_code += [code] * per
            d_len += [ln] * per
            code += 1
    freq = [0] * (T + 1); prnt = [0] * (T + NC); son = [0] * T
    for i in range(NC):
        freq[i] = 1; son[i] = i + T; prnt[i + T] = i
    i, j = 0, NC
    while j <= R:
        freq[j] = freq[i] + freq[i + 1]; son[j] = i
        prnt[i] = prnt[i + 1] = j
        i += 2; j += 1
    freq[T] = 0xFFFF; prnt[R] = 0
    buf = bytearray(b" " * N)
    r = N - F
    pos = [0]; nbits = len(src) * 8

    def bit():
        k = pos[0]; pos[0] += 1
        if k >= nbits:
            raise EOFError
        return (src[k >> 3] >> (7 - (k & 7))) & 1

    def byte():
        v = 0
        for _ in range(8):
            v = (v << 1) | bit()
        return v

    def reconstruct():
        j = 0
        for i in range(T):
            if son[i] >= T:
                freq[j] = (freq[i] + 1) >> 1; son[j] = son[i]; j += 1
        i, j = 0, NC
        while j < T:
            k = i + 1
            f = freq[j] = freq[i] + freq[k]
            k = j - 1
            while f < freq[k]:
                k -= 1
            k += 1
            freq[k + 1:j + 1] = freq[k:j]; freq[k] = f
            son[k + 1:j + 1] = son[k:j]; son[k] = i
            i += 2; j += 1
        for i in range(T):
            k = son[i]
            if k >= T:
                prnt[k] = i
            else:
                prnt[k] = prnt[k + 1] = i

    def update(c):
        if freq[R] == MAXF:
            reconstruct()
        c = prnt[c + T]
        while True:
            freq[c] += 1; k = freq[c]
            l = c + 1
            if k > freq[l]:
                l += 1
                while k > freq[l]:
                    l += 1
                l -= 1
                freq[c] = freq[l]; freq[l] = k
                i = son[c]; prnt[i] = l
                if i < T: prnt[i + 1] = l
                j = son[l]; son[l] = i
                prnt[j] = c
                if j < T: prnt[j + 1] = c
                son[c] = j
                c = l
            c = prnt[c]
            if c == 0:
                break

    out = bytearray()
    try:
        while True:
            c = son[R]
            while c < T:
                c = son[c + bit()]
            c -= T
            update(c)
            if c < 256:
                out.append(c); buf[r] = c; r = (r + 1) & (N - 1)
            else:
                i = byte()
                cc = d_code[i] << 6; j = d_len[i] - 2
                while j > 0:
                    i = (i << 1) | bit(); j -= 1
                posn = cc | (i & 0x3F)
                i = (r - posn - 1) & (N - 1)
                j = c - 255 + TH
                for k in range(j):
                    c = buf[(i + k) & (N - 1)]
                    out.append(c); buf[r] = c; r = (r + 1) & (N - 1)
    except EOFError:
        pass
    return bytes(out)

def main(src, dst):
    d = open(src, "rb").read()
    if d[:2] == b"td":
        d = d[:12] + lzhuf_decode(d[12:])
    elif d[:2] != b"TD":
        sys.exit("not a TD0 file")
    stepping, sides = d[7], d[9]
    p = 12
    if stepping & 0x80:
        clen = struct.unpack_from("<H", d, p + 2)[0]
        print("comment:", d[p + 10:p + 10 + clen].replace(b"\0", b"\n").decode("latin1").strip())
        p += 10 + clen
    secs = {}
    geom = set()
    while True:
        n, cyl, head = d[p], d[p + 1], d[p + 2]
        p += 4
        if n == 0xFF:
            break
        for _ in range(n):
            c, h, sid, sz, flags = d[p:p + 5]
            p += 6
            size = 128 << sz
            if flags & 0x30:   # no data / deleted-no-data
                data = b"\0" * size
            else:
                blen = struct.unpack_from("<H", d, p)[0]
                m = d[p + 2]
                blk = d[p + 3:p + 2 + blen]
                p += 2 + blen
                out = bytearray()
                if m == 0:
                    out = blk
                elif m == 1:
                    cnt, pat = struct.unpack_from("<H2s", blk)
                    out = pat * cnt
                elif m == 2:
                    i = 0
                    while i < len(blk):
                        t, ln = blk[i], blk[i + 1]
                        i += 2
                        if t == 0:
                            out += blk[i:i + ln]; i += ln
                        else:
                            out += blk[i:i + (1 << t)] * ln; i += (1 << t)
                else:
                    sys.exit("unknown sector method %d" % m)
                data = bytes(out[:size])
            secs[(cyl, head, sid)] = data
            geom.add((cyl, head, sid, size))
    cyls = max(k[0] for k in secs) + 1
    heads = max(k[1] for k in secs) + 1
    per = {}
    for c, h, s, sz in geom:
        per.setdefault((c, h), []).append((s, sz))
    print("cyls", cyls, "heads", heads, "sides(hdr)", sides)
    for key in sorted(per)[:3] + sorted(per)[-2:]:
        print(" track", key, "sector ids", sorted(s for s, _ in per[key]), "size", per[key][0][1])
    with open(dst, "wb") as f:
        for (c, h) in sorted(per, key=lambda k: (k[0], k[1])):
            for s, sz in sorted(per[(c, h)]):
                f.write(secs[(c, h, s)])
    print("wrote", dst)

if __name__ == "__main__":
    main(*sys.argv[1:3])
