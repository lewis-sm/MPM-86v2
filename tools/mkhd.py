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
import cpmdisk

CYLS, HEADS, SPT = 615, 4, 17
SECSIZE = 512
FORMAT = cpmdisk.FORMATS["hd"]
TRACK, BLOCK, NBLOCKS, NDIR = FORMAT.track, FORMAT.block, FORMAT.nblocks, FORMAT.ndir
RESERVED = FORMAT.reserved             # CP/M tracks in cylinder 0
DIR_OFF, IMG_SIZE = FORMAT.dir_off, FORMAT.size
LOADER_MAX = 17 * SECSIZE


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
    img = cpmdisk.blank(FORMAT)
    img[0:512] = make_mbr(boot_cmd)
    body = cmd_body(loader_cmd)
    if len(body) > LOADER_MAX:
        sys.exit("MPMLDR code is %d bytes (max %d)" % (len(body), LOADER_MAX))
    img[512:512 + len(body)] = body
    vol = cpmdisk.Volume(img, FORMAT)
    try:
        for f in files:      # (name, data), or (name, data, user area, shared) for another user area
            name, data = f[0], f[1]
            vol.put(name, data, user=f[2] if len(f) > 2 else 0,
                    shared=f[3] if len(f) > 3 else name.upper() in shared, pad=b"\0")
    except cpmdisk.DiskError as e:
        sys.exit(str(e))
    open(out, "wb").write(img)
    return len(vol.used_blocks()) - 1


if __name__ == "__main__":
    print("library module; see tools/build_pc1640.py --hd")
