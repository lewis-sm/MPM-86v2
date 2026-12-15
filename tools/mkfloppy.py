#!/usr/bin/env python3
"""Build a 360K pure CP/M-86 floppy image for the PC1640 XIOS.

Geometry (matches xios/PC360.DEF): 40 cylinders x 2 heads x 9 sectors x 512 bytes.
CP/M "track" T = one head of one cylinder (T = cyl*2 + head) = 36 records of 128 bytes;
image offset = T * 4608.  Tracks 0-1 are reserved: the boot sector, then the MPMLDR code
(17 sectors).  Directory: 64 entries in block 0 at track 2; 2K blocks; 1-byte pointers.
"""
import os, sys, types
import cpmdisk

FORMAT = cpmdisk.FORMATS["360"]
TRACK, BLOCK, NBLOCKS = FORMAT.track, FORMAT.block, FORMAT.nblocks
DIR_OFF, IMG_SIZE = FORMAT.dir_off, FORMAT.size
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


def geometry(fmt):
    """What cpmimage.Layout needs of a floppy format ("360" or "720"), in the shape of this module's constants."""
    f = cpmdisk.FORMATS[fmt]
    return types.SimpleNamespace(DIR_OFF=f.dir_off, BLOCK=f.block, NBLOCKS=f.nblocks, IMG_SIZE=f.size)


def build(out, boot_cmd, loader_cmd, files, shared=(), fmt="360"):
    FORMAT = cpmdisk.FORMATS[fmt]
    img = cpmdisk.blank(FORMAT)
    img[0:512] = make_boot(boot_cmd)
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
    print("library module; see tools/build_pc1640.py")
