"""Keep the user's own files when a disk image is built again.

carry_over(old, new, layout) copies, from the OLD image's bytes into the NEW image's, every file whose user
area and name the new build does not itself supply. Directory entries are copied as they are (user area,
attributes, extents, holes of random-access files); only their block numbers are renumbered into free blocks
of the new image. Files the build supplies come from the build, even if the user changed them on the old image.
"""


class Layout:
    def __init__(self, module, ndir, pointer_bytes):
        """MODULE is mkhd or mkfloppy; NDIR directory entries; block pointers of POINTER_BYTES bytes."""
        self.dir_off, self.block, self.nblocks = module.DIR_OFF, module.BLOCK, module.NBLOCKS
        self.size, self.ndir, self.ptr = module.IMG_SIZE, ndir, pointer_bytes


def _entries(img, lay):
    for i in range(lay.ndir):
        o = lay.dir_off + i * 32
        yield o, bytes(img[o:o + 32])


def _key(e):
    return e[0], bytes(c & 0x7F for c in e[1:12])        # user area and name, without attribute bits


def _blocks(e, lay):
    """The 16 pointer bytes as block numbers (0 = none)."""
    return [int.from_bytes(e[16 + k:16 + k + lay.ptr], "little") for k in range(0, 16, lay.ptr)]


def carry_over(old, new, lay, retired=()):
    """Copy the old image's own files into NEW (a bytearray). -> sorted list of (user, 'NAME.EXT') copied.
    RETIRED names files of user area 0 that earlier builds supplied: they are left behind.
    Raises ValueError, leaving the caller to keep the old image, if the old one cannot be read or does not fit."""
    if len(old) != lay.size:
        raise ValueError("the old image has the wrong size")
    first = -(-lay.ndir * 32 // lay.block)                # blocks of the directory itself
    supplied, used, free = set(), set(range(first)), []
    for o, e in _entries(new, lay):
        if e[0] < 16:
            supplied.add(_key(e))
            used.update(b for b in _blocks(e, lay) if b)
        else:
            free.append(o)
    for name in retired:
        stem, _, ext = name.partition(".")
        supplied.add((0, (stem.ljust(8) + ext.ljust(3)).encode("latin1")))
    spare = (b for b in range(first, lay.nblocks) if b not in used)
    copied, taken = set(), set()
    for _, e in _entries(old, lay):
        if e[0] >= 16 or _key(e) in supplied:             # deleted entry, or a file the build supplies
            continue
        pointers = []
        for b in _blocks(e, lay):
            if b:
                if b < first or b >= lay.nblocks or b in taken:
                    raise ValueError("the old image's directory is damaged (block %d)" % b)
                taken.add(b)
                n = next(spare, None)
                if n is None:
                    raise ValueError("your files no longer fit on the new image")
                src, dst = lay.dir_off + b * lay.block, lay.dir_off + n * lay.block
                new[dst:dst + lay.block] = old[src:src + lay.block]
                b = n
            pointers.append(b)
        if not free:
            raise ValueError("your files no longer fit in the new image's directory")
        o = free.pop(0)
        new[o:o + 32] = e[:16] + b"".join(p.to_bytes(lay.ptr, "little") for p in pointers)
        name = _key(e)[1].decode("latin1")
        copied.add((e[0], (name[:8].strip() + "." + name[8:].strip()).rstrip(".")))
    return sorted(copied)
