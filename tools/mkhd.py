#!/usr/bin/env python3
"""Build a 20 MB hard-disk image (615 cylinders x 4 heads x 17 sectors x 512 bytes) for the PC1640 XIOS.

Cylinder 0 is outside the CP/M volume: sector 1 is the boot sector with the partition table, sectors 2-18
(17 sectors, continuing on head 1) hold the MPMLDR code. The partition (type DBh, active) is cylinders
1-614 and holds the CP/M-86 volume: a CP/M "track" T is one head of one cylinder (17 sectors = 68 records
of 128 bytes), so image offset = T * 8704; tracks 0-3 (cylinder 0) are the reserved system tracks. 4K
blocks, 5200 blocks, 512 directory entries (blocks 0-3), 2-byte block pointers.
Matches the hard disk in xios/PCHD.DEF (C:) and PCHDLD.DEF (the loader); the 86Box drive is 17,4,615.
"""
import os, sys

CYLS, HEADS, SPT = 615, 4, 17
SECSIZE = 512
TRACK = SPT * SECSIZE                  # one CP/M track (a head of a cylinder)
RESERVED = HEADS                       # CP/M tracks in cylinder 0
BLOCK = 4096
NBLOCKS = 5200
NDIR = 512
DIR_OFF = RESERVED * TRACK
IMG_SIZE = CYLS * HEADS * TRACK
LOADER_MAX = 17 * SECSIZE
DIR_BLOCKS = NDIR * 32 // BLOCK


def cmd_body(data):
    """Code group of a CMD file (strip the 128-byte header, honour the group length)."""
    ln = int.from_bytes(data[1:3], "little") * 16
    return data[128:128 + ln]


def chs(cyl, head, sec):
    return bytes([head, (sec & 0x3F) | ((cyl >> 2) & 0xC0), cyl & 0xFF])


def make_mbr(boot_cmd):
    body = cmd_body(boot_cmd).rstrip(b"\0")
    if len(body) > 446:
        sys.exit("boot sector code is %d bytes (max 446 before the partition table)" % len(body))
    first = RESERVED // HEADS            # first cylinder of the partition
    part = bytes([0x80]) + chs(first, 0, 1) + bytes([0xDB]) + chs(CYLS - 1, HEADS - 1, SPT)
    part += (first * HEADS * SPT).to_bytes(4, "little") + ((CYLS - first) * HEADS * SPT).to_bytes(4, "little")
    return body.ljust(446, b"\0") + part + bytes(48) + b"\x55\xaa"


def build(out, boot_cmd, loader_cmd, files, shared=()):
    img = bytearray(IMG_SIZE)
    img[DIR_OFF:DIR_OFF + NDIR * 32] = b"\xe5" * (NDIR * 32)
    img[0:512] = make_mbr(boot_cmd)
    body = cmd_body(loader_cmd)
    if len(body) > LOADER_MAX:
        sys.exit("MPMLDR code is %d bytes (max %d)" % (len(body), LOADER_MAX))
    img[512:512 + len(body)] = body
    dirents = []
    nxt = DIR_BLOCKS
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
        for e in range(-(-recs // 256) or 1):      # one directory entry covers 8 blocks = 256 records
            n = min(256, recs - e * 256)
            ex, rc = (2 * e + 1, n - 128) if n > 128 else (2 * e, n)
            ptrs = b"".join(b.to_bytes(2, "little") for b in blocks[e * 8:(e + 1) * 8])
            dirents.append(bytes([0]) + nm + bytes([ex, 0, 0, rc]) + ptrs.ljust(16, b"\0"))
    if len(dirents) > NDIR:
        sys.exit("directory full")
    for i, ent in enumerate(dirents):
        img[DIR_OFF + i * 32:DIR_OFF + i * 32 + 32] = ent
    open(out, "wb").write(img)
    return nxt - 1


if __name__ == "__main__":
    print("library module; see tools/build_pc1640.py --hd")
