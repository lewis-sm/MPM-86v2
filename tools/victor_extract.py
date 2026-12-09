#!/usr/bin/env python3
"""Copy the files out of a Victor 9000 (Sirius 1) CP/M-86 single-sided disk image.

    python tools/victor_extract.py IMAGE OUTDIR

IMAGE is a plain sector image of 626688 bytes: tracks in order, the sectors of each track in sector-number order.
Files of user area 0 go to OUTDIR, those of another area to OUTDIR/uN. Files already there are overwritten.

The layout was worked out from a few disks (CIS COBOL distributions), not from a Victor manual: 80 tracks of 19
down to 12 sectors of 512 bytes, logical sectors four apart in each track, the directory at the sector the disk label names
(1 on one disk, 76, the fifth track, on others), 2K blocks with 16-bit numbers, 128 directory entries.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cpmdisk

SECTOR, BLOCK, ENTRIES = 512, 2048, 128
ZONES = ((4, 19), (12, 18), (11, 17), (11, 16), (10, 15), (12, 14), (11, 13), (9, 12))   # (tracks, sectors a track)
SIZE = sum(t * s for t, s in ZONES) * SECTOR


def skew(n):
    """-> the places of a track of N sectors in logical order: four apart, on by one where already taken."""
    order, p = [], 0
    for _ in range(n):
        while p in order:
            p = (p + 1) % n
        order.append(p)
        p = (p + 4) % n
    return order


def logical(img):
    """-> the image's sectors in the order CP/M numbers them."""
    out, start = bytearray(), 0
    for tracks, n in ZONES:
        order = skew(n)
        for _ in range(tracks):
            for place in order:
                at = (start + place) * SECTOR
                out += img[at:at + SECTOR]
            start += n
    return bytes(out)


def files(img):
    """-> {(user, 'NAME.EXT'): contents}. ValueError if this is not such a disk."""
    if len(img) != SIZE:
        raise ValueError("%d bytes: a Victor single-sided disk has %d" % (len(img), SIZE))
    start = int.from_bytes(img[0x1C:0x1E], "little")     # from the disk label: where the directory begins
    if int.from_bytes(img[0x1A:0x1C], "little") != SECTOR or not 0 < start < SIZE // SECTOR:
        raise ValueError("no Victor disk label in the first sector")
    data = logical(img)[start * SECTOR:]
    extents = {}
    for k in range(ENTRIES):
        e = data[k * 32:k * 32 + 32]
        if e[0] > 15:
            continue
        raw = bytes(c & 0x7F for c in e[1:12])
        if any(not 0x20 <= c < 0x7F for c in raw) or raw[0] == 0x20:
            raise ValueError("directory entry %d is not a file name: this is not the layout expected" % k)
        base, ext = raw[:8].decode().rstrip(), raw[8:].decode().rstrip()
        blocks = [int.from_bytes(e[16 + 2 * i:18 + 2 * i], "little") for i in range(8)]
        extents.setdefault((e[0], base + "." + ext if ext else base), []).append((e[12] + 32 * e[14], e[15], blocks))
    out = {}
    for key, found in extents.items():
        buf = bytearray()
        for number, records, blocks in sorted(found):
            at = number * 16384
            buf.extend(bytes(max(0, at - len(buf))))
            chunk = b"".join(data[b * BLOCK:(b + 1) * BLOCK] for b in blocks if b)
            buf += chunk[:records * 128]
        out[key] = bytes(buf)
    if not out:
        raise ValueError("no files: this is not the layout expected")
    return out


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        sys.exit(__doc__)
    image, outdir = args[0], args[1].rstrip('\\/"') or "."
    try:
        found = files(open(image, "rb").read())
    except (OSError, ValueError) as e:
        sys.exit("%s: %s" % (image, e))
    for (user, name), data in sorted(found.items()):
        folder = os.path.join(outdir, "u%d" % user) if user else outdir
        os.makedirs(folder, exist_ok=True)
        open(os.path.join(folder, cpmdisk.safe_host_name(name)), "wb").write(data)
        print("%2d %-12s %7d" % (user, name, len(data)))
    print(len(found), "files in", outdir)


if __name__ == "__main__":
    main()
