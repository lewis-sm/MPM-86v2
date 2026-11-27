#!/usr/bin/env python3
"""Build a 360K pure CP/M-86 floppy image for the PC1640 XIOS.

Geometry (matches xios/PC360.DEF): 40 cylinders x 2 heads x 9 sectors x 512 bytes.
CP/M "track" T = one head of one cylinder (T = cyl*2 + head) = 36 records of 128 bytes;
image offset = T * 4608.  Tracks 0-1 are reserved: the boot sector, then the MPMLDR code
(17 sectors).  Directory: 64 entries in block 0 at track 2; 2K blocks; 1-byte pointers.
"""
import os, sys

TRACK = 4608
BLOCK = 2048
NBLOCKS = 175
DIR_OFF = 2 * TRACK
IMG_SIZE = 80 * TRACK
LOADER_MAX = 17 * 512


def cmd_body(data):
    """Code group of a CMD file (strip the 128-byte header, honour the group length)."""
    ln = int.from_bytes(data[1:3], "little") * 16
    return data[128:128 + ln]


def make_boot(boot_cmd):
    body = cmd_body(boot_cmd).rstrip(b"\0")
    if len(body) > 510:
        sys.exit("boot sector code is %d bytes (max 510)" % len(body))
    return body.ljust(510, b"\0") + b"\x55\xaa"


def build(out, boot_cmd, loader_cmd, files, shared=()):
    img = bytearray(b"\xe5" * IMG_SIZE)
    img[0:2 * TRACK] = bytes(2 * TRACK)
    img[0:512] = make_boot(boot_cmd)
    body = cmd_body(loader_cmd)
    if len(body) > LOADER_MAX:
        sys.exit("MPMLDR code is %d bytes (max %d)" % (len(body), LOADER_MAX))
    img[512:512 + len(body)] = body
    dirents = []
    nxt = 1
    for name, data in files:
        base, _, ext = name.upper().partition(".")
        nm = base.ljust(8).encode() + ext.ljust(3).encode()
        if name.upper() in shared:      # read-only + system attributes (bit 7 of the first two type letters)
            nm = nm[:8] + bytes([nm[8] | 0x80, nm[9] | 0x80]) + nm[10:]
        data = data + b"\0" * (-len(data) % 128)
        recs = len(data) // 128
        nblk = -(-len(data) // BLOCK)
        if nxt + nblk > NBLOCKS:
            sys.exit("disk full adding " + name)
        blocks = list(range(nxt, nxt + nblk))
        for i, b in enumerate(blocks):
            chunk = data[i * BLOCK:(i + 1) * BLOCK]
            o = DIR_OFF + b * BLOCK
            img[o:o + BLOCK] = chunk.ljust(BLOCK, b"\0")
        nxt += nblk
        for e in range(-(-recs // 256) or 1):
            n = min(256, recs - e * 256)
            ex, rc = (2 * e + 1, n - 128) if n > 128 else (2 * e, n)
            ptrs = blocks[e * 16:(e + 1) * 16]
            ent = bytes([0]) + nm + bytes([ex, 0, 0, rc]) + bytes(ptrs).ljust(16, b"\0")
            dirents.append(ent)
    if len(dirents) > 64:
        sys.exit("directory full")
    for i in range(64):
        o = DIR_OFF + i * 32
        img[o:o + 32] = dirents[i] if i < len(dirents) else b"\xe5" * 32
    open(out, "wb").write(img)
    return nxt - 1


if __name__ == "__main__":
    print("library module; see tools/build_pc1640.py")
