#!/usr/bin/env python3
"""Create, list and change MP/M-86 (CP/M-86 format) disk images on the host. Python 3 only; Windows and Linux.

  python tools/cpmdisk.py new IMAGE [--format 320|360|720|1200|1440|hd] a blank, formatted data disk (default 360)
  python tools/cpmdisk.py list IMAGE [--user N]               files of every user area, or of one
  python tools/cpmdisk.py put IMAGE FILE|FOLDER... [--user N] [--shared] [--replace] [--as NAME.EXT]
  python tools/cpmdisk.py get IMAGE [PATTERN...] [--user N] [--to FOLDER] [--text] [--force]
  python tools/cpmdisk.py rm IMAGE PATTERN... [--user N]
  python tools/cpmdisk.py check IMAGE                         is the directory consistent?

The format of an existing image is recognised by its size. --user is 0 to 15 (default 0). PATTERNs are CP/M
style (*.TXT, WS*.*, *.*) and need quotes in a Linux shell. A command that changes an image does all of it or
none of it. See docs/disk-tool.md.
"""
import argparse, fnmatch, glob, os, sys


class DiskError(Exception):
    pass


class Format:
    """The shape of a volume. A CP/M "track" is one head of one cylinder; RESERVED of them precede the directory.
    The image holds the tracks cylinder by cylinder, head 0 then head 1, and CP/M normally numbers them the same
    way. UP_AND_OVER (two heads): CP/M fills head 0 outwards, then head 1 back from the last cylinder. ID is
    (offset, byte) that marks the format on the disk."""

    def __init__(self, name, size, track, reserved, block, nblocks, ndir, about, up_and_over=False, id=None):
        self.name, self.size, self.track, self.reserved = name, size, track, reserved
        self.block, self.nblocks, self.ndir, self.about = block, nblocks, ndir, about
        self.up_and_over, self.id = up_and_over, id
        self.dir_off = reserved * track                           # in CP/M's order, like every offset() takes
        self.ptr = 1 if nblocks <= 256 else 2                     # bytes per block pointer
        self.nptr = 16 // self.ptr                                # pointers per directory entry
        self.exm = self.nptr * block // 16384 - 1                 # 16K logical extents per entry, less one
        self.dir_blocks = -(-ndir * 32 // block)

    def offset(self, pos):
        """Where in the image is byte POS of the volume, counted in CP/M's track order?"""
        if not self.up_and_over:
            return pos
        t, within = divmod(pos, self.track)
        cylinders = self.size // self.track // 2
        physical = 2 * t if t < cylinders else 2 * (2 * cylinders - 1 - t) + 1
        return physical * self.track + within


# the diskdefs in xios/*.DEF must agree with "360" and "hd"; "720" is drive B: of a build.py --drive-b 720 build (docs/machines.md). "320" is
# IBM PC CP/M-86's double-sided disk (the parameters in its CPM.SYS), which MP/M here cannot read
FORMATS = {f.name: f for f in (
    Format("320", 80 * 4096, 4096, 1, 2048, 158, 64, "320K IBM PC CP/M-86 floppy (40 x 2 x 8); MP/M here cannot read it",
           up_and_over=True, id=(511, 1)),
    Format("360", 80 * 4608, 4608, 2, 2048, 175, 64, "360K floppy (40 x 2 x 9)"),
    Format("720", 160 * 4608, 4608, 2, 2048, 355, 256, "720K floppy (80 x 2 x 9); MP/M reads it as drive A: or B: of a --drive-a/--drive-b 720 build"),
    Format("1200", 160 * 7680, 7680, 2, 4096, 296, 256, "1.2 MB floppy (80 x 2 x 15); MP/M reads it as drive A: or B: of a --drive-a/--drive-b 1200 build"),
    Format("1440", 160 * 9216, 9216, 2, 4096, 355, 256, "1.44 MB floppy (80 x 2 x 18); MP/M reads it as drive A: or B: of a --drive-a/--drive-b 1440 build"),
    Format("hd", 615 * 4 * 8704, 8704, 4, 4096, 5200, 512, "20 MB hard disk (615 x 4 x 17)"),
)}


def blank(fmt):
    """A freshly formatted image: empty reserved tracks and directory. Not bootable."""
    img = bytearray((b"\xe5" if fmt.name != "hd" else b"\0") * fmt.size)
    img[:fmt.dir_off] = bytes(fmt.dir_off)                       # (the first track is first in every order)
    if fmt.id:
        img[fmt.id[0]] = fmt.id[1]
    for pos in range(fmt.dir_off, fmt.dir_off + fmt.ndir * 32, 32):
        img[fmt.offset(pos):fmt.offset(pos) + 32] = b"\xe5" * 32
    return img


BAD_CHARS = set(' <>.,;:=?*[]%|()/\\"')


def cpm_name(name):
    """'name.ext' -> the 11 directory bytes. Raises DiskError for a name MP/M cannot use."""
    base, _, ext = name.upper().partition(".")
    if not 1 <= len(base) <= 8 or len(ext) > 3 or any(c in BAD_CHARS or not " " < c < "\x7f" for c in base + ext):
        raise DiskError("%r is not a CP/M file name (1-8 characters, a dot, up to 3)" % name)
    return base.ljust(8).encode() + ext.ljust(3).encode()


def _plain(raw):
    return bytes(c & 0x7F for c in raw)                           # without the attribute bits


def _show(raw):
    s = _plain(raw).decode("latin1")
    base, ext = s[:8].rstrip(), s[8:].rstrip()
    return base + "." + ext if ext else base


def matches(name, pattern):
    """CP/M-style match of 'NAME.EXT': name and type are matched separately; '*' alone means every file."""
    if pattern == "*":
        return True
    n, _, e = name.upper().partition(".")
    pn, _, pe = pattern.upper().partition(".")
    return fnmatch.fnmatchcase(n, pn) and fnmatch.fnmatchcase(e, pe)


class Volume:
    """The files on an image held in a bytearray (changed in place)."""

    def __init__(self, img, fmt=None):
        if fmt is None:
            fmt = next((f for f in FORMATS.values() if f.size == len(img)), None)
            if fmt is None:
                raise DiskError("%d bytes is not the size of a known format (%s)" %
                                (len(img), ", ".join("%s: %d" % (f.name, f.size) for f in FORMATS.values())))
        self.img, self.fmt = img, fmt

    # ---- directory
    def _entry(self, i):
        o = self.fmt.offset(self.fmt.dir_off + i * 32)
        return bytes(self.img[o:o + 32])

    def _set_entry(self, i, e):
        o = self.fmt.offset(self.fmt.dir_off + i * 32)
        self.img[o:o + 32] = e

    def _entries(self):
        return ((i, self._entry(i)) for i in range(self.fmt.ndir))

    def _pointers(self, e):
        p = self.fmt.ptr
        return [int.from_bytes(e[16 + k:16 + k + p], "little") for k in range(0, 16, p)]

    @staticmethod
    def _extent(e):
        return (e[12] & 0x1F) | (e[14] & 0x3F) << 5

    def files(self):
        """{(user, 'NAME.EXT'): [entries in extent order]}"""
        out = {}
        for _, e in self._entries():
            if e[0] < 16:
                out.setdefault((e[0], _show(e[1:12])), []).append(e)
        for ents in out.values():
            ents.sort(key=self._extent)
        return out

    def problems(self):
        """What is wrong with the directory (empty list = nothing)."""
        probs, owner = [], {}
        for _, e in self._entries():
            if e[0] >= 16:
                continue                                          # unused, password or label/stamp entry
            name = _show(e[1:12])
            for b in self._pointers(e):
                if not b:
                    continue
                if not self.fmt.dir_blocks <= b < self.fmt.nblocks:
                    probs.append("%d:%s: block %d out of range" % (e[0], name, b))
                elif b in owner:
                    probs.append("%d:%s: block %d also used by %s" % (e[0], name, b, owner[b]))
                owner[b] = "%d:%s" % (e[0], name)
        return probs

    def used_blocks(self):
        used = set(range(self.fmt.dir_blocks))
        for _, e in self._entries():
            if e[0] < 16:
                used.update(b for b in self._pointers(e) if b)
        return used

    # ---- files
    def size(self, ents):
        """Length in bytes (a multiple of 128) of the file with these directory entries."""
        return max(self._extent(e) * 128 + e[15] for e in ents) * 128

    def read(self, name, user=0):
        """Contents of the file, or None. Holes of a random-access file read as zeros."""
        ents = self.files().get((user, name.upper().rstrip(".")))
        if ents is None:
            return None
        f = self.fmt
        data = bytearray(self.size(ents))
        for e in ents:
            start = (self._extent(e) & ~f.exm) * 16384
            for k, b in enumerate(self._pointers(e)):
                o = start + k * f.block
                n = min(f.block, len(data) - o)
                if b and n > 0:
                    src = f.offset(f.dir_off + b * f.block)       # a block never crosses a track
                    data[o:o + n] = self.img[src:src + n]
        return bytes(data)

    def put(self, name, data, user=0, shared=False, replace=False, pad=b"\x1a"):
        """Write a file. SHARED sets read-only + system, which lets MP/M open it from every user area (user 0)
        for several programs at once. The last 128-byte record is filled with PAD (^Z ends a text file)."""
        f = self.fmt
        raw = cpm_name(name)
        name = _show(raw)
        if (user, name) in self.files():
            if not replace:
                raise DiskError("%d:%s is already on the disk" % (user, name))
            self.delete(name, user)
        if shared:
            raw = raw[:8] + bytes([raw[8] | 0x80, raw[9] | 0x80]) + raw[10:]
        data = data + pad * (-len(data) % 128)
        records = len(data) // 128
        nblocks = -(-len(data) // f.block)
        used = self.used_blocks()
        free = [b for b in range(f.nblocks) if b not in used]
        if nblocks > len(free):
            raise DiskError("disk full: %s needs %d blocks of %dK, %d are free" %
                            (name, nblocks, f.block // 1024, len(free)))
        per_entry = f.nptr * f.block // 128                       # records one directory entry covers
        count = -(-records // per_entry) or 1
        slots = [i for i, e in self._entries() if e[0] == 0xE5]
        if count > len(slots):
            raise DiskError("directory full adding %s" % name)
        blocks = free[:nblocks]
        for i, b in enumerate(blocks):
            o = f.offset(f.dir_off + b * f.block)
            self.img[o:o + f.block] = data[i * f.block:(i + 1) * f.block].ljust(f.block, b"\0")
        for k in range(count):
            n = min(per_entry, records - k * per_entry)
            last = (n - 1) // 128 if n else 0                     # last logical extent used within this entry
            ex = k * (f.exm + 1) + last
            ptrs = b"".join(b.to_bytes(f.ptr, "little") for b in blocks[k * f.nptr:(k + 1) * f.nptr])
            self._set_entry(slots[k], bytes([user]) + raw + bytes([ex & 0x1F, 0, ex >> 5, n - last * 128])
                            + ptrs.ljust(16, b"\0"))

    def delete(self, name, user=0):
        """Delete a file (and its password entry, if it has one)."""
        want = (name.upper().rstrip("."), (user, user + 16))
        found = False
        for i, e in self._entries():
            if e[0] in want[1] and _show(e[1:12]) == want[0]:
                self._set_entry(i, b"\xe5" + e[1:])
                found = found or e[0] == user
        if not found:
            raise DiskError("%d:%s is not on the disk" % (user, want[0]))


# ---------------------------------------------------------------- command line
def load(path):
    try:
        return Volume(bytearray(open(path, "rb").read()))
    except OSError as e:
        raise DiskError("cannot read %s: %s" % (path, e.strerror))


def save(path, img):
    tmp = path + ".tmp"
    open(tmp, "wb").write(img)
    try:
        os.replace(tmp, path)
    except PermissionError:
        os.remove(tmp)
        raise DiskError("cannot replace %s: close 86Box (or whatever has the image open) and try again" % path)


def writable(vol):
    probs = vol.problems()
    if probs:
        raise DiskError("the directory is damaged, nothing was changed: " + "; ".join(probs[:5]))


def host_files(args):
    """The command line's files and folders -> [(host path, shared by the folder's .shared list)]"""
    out = []
    for a in args:
        paths = [a] if os.path.exists(a) else sorted(glob.glob(a))    # Windows shells do not expand wildcards
        if not paths:
            raise DiskError("no such file: " + a)
        for p in paths:
            if not os.path.isdir(p):
                out.append((p, False))
                continue
            listing = os.path.join(p, ".shared")
            shared = set(open(listing).read().upper().split()) if os.path.exists(listing) else set()
            for n in sorted(os.listdir(p)):
                if not n.startswith(".") and os.path.isfile(os.path.join(p, n)):
                    out.append((os.path.join(p, n), n.upper() in shared))
    return out


def safe_host_name(name):
    """A file name from an image, made safe to create on the host."""
    name = "".join("_" if c in '<>:"/\\|?*' or not " " <= c < "\x7f" else c for c in name).rstrip(" .") or "_"
    reserved = {"CON", "PRN", "AUX", "NUL"} | {p + str(i) for p in ("COM", "LPT") for i in range(10)}
    return "_" + name if name.split(".")[0].upper() in reserved else name


def cmd_new(a):
    if os.path.exists(a.image):
        raise DiskError(a.image + " already exists")
    save(a.image, blank(FORMATS[a.format]))
    print("made %s: %s, empty, not bootable" % (a.image, FORMATS[a.format].about))


def cmd_list(a):
    vol = load(a.image)
    shown = 0
    for (user, name), ents in sorted(vol.files().items()):
        if a.user is None or user == a.user:
            t = ents[0][9:12]
            attr = "".join(c if t[i] & 0x80 else "-" for i, c in enumerate("RSA"))
            print("%2d  %-12s %9d  %s" % (user, name, vol.size(ents), attr))
            shown += 1
    f = vol.fmt
    free = f.nblocks - len(vol.used_blocks())
    entries = sum(e[0] == 0xE5 for _, e in vol._entries())
    print("%d files; %s: %dK free, %d directory entries free" % (shown, f.about.split(";")[0], free * f.block // 1024, entries))
    counts = {}                 # user area (or 'other': a label or date stamp) -> directory entries in use
    for _, e in vol._entries():
        if e[0] != 0xE5:
            key = e[0] if e[0] < 16 else "other"
            counts[key] = counts.get(key, 0) + 1
    print("directory entries in use (one per %dK of a file; the disk's %d are shared by all user areas):" % (f.nptr * f.block // 1024, f.ndir))
    for key in sorted(counts, key=lambda k: (k == "other", k)):
        print("  %-10s %4d of %d" % ("user %s" % key if key != "other" else "other", counts[key], f.ndir))
    print("  %-10s %4d of %d  (%d free)" % ("total", f.ndir - entries, f.ndir, entries))
    for p in vol.problems():
        print("DAMAGED:", p)


def cmd_put(a):
    vol = load(a.image)
    writable(vol)
    files = host_files(a.files)
    if a.rename and len(files) != 1:
        raise DiskError("--as names one file; %d were given" % len(files))
    done = set()
    for path, shared in files:
        name = a.rename or os.path.basename(path)
        key = _show(cpm_name(name))
        if key in done:
            raise DiskError("two of the files are called %s on the disk" % key)
        done.add(key)
        vol.put(name, open(path, "rb").read(), a.user, a.shared or shared, a.replace)
    save(a.image, vol.img)
    print("put %d file%s in user area %d: %s" % (len(done), "" if len(done) == 1 else "s", a.user, ", ".join(sorted(done))))


def selected(vol, patterns, user):
    names = sorted(n for u, n in vol.files() if u == user)
    out = []
    for p in patterns:
        hit = [n for n in names if matches(n, p)]
        if not hit:
            raise DiskError("nothing in user area %d matches %s" % (user, p))
        out += [n for n in hit if n not in out]
    return out


def cmd_get(a):
    vol = load(a.image)
    out = []
    for name in selected(vol, a.patterns or ["*"], a.user):
        path = os.path.join(a.to, safe_host_name(name))
        if os.path.exists(path) and not a.force:
            raise DiskError("%s already exists (--force overwrites)" % path)
        if path.upper() in (p.upper() for p, _ in out):
            raise DiskError("two files on the disk would both be written to " + path)
        data = vol.read(name, a.user)
        if a.text:
            data = data.split(b"\x1a")[0]
        out.append((path, data))
    os.makedirs(a.to, exist_ok=True)
    for path, data in out:
        open(path, "wb").write(data)
        print("%s  %d bytes" % (path, len(data)))
    for p in vol.problems():
        print("DAMAGED:", p)


def cmd_rm(a):
    vol = load(a.image)
    writable(vol)
    names = selected(vol, a.patterns, a.user)
    for name in names:
        vol.delete(name, a.user)
    save(a.image, vol.img)
    print("deleted from user area %d: %s" % (a.user, ", ".join(names)))


def cmd_check(a):
    probs = load(a.image).problems()
    for p in probs:
        print("DAMAGED:", p)
    if probs:
        sys.exit(1)
    print("directory consistent")


def user_area(text):
    n = int(text)
    if not 0 <= n <= 15:
        raise argparse.ArgumentTypeError("a user area is 0 to 15")
    return n


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    def command(name, fn, user=0):
        s = sub.add_parser(name)
        s.set_defaults(fn=fn)
        s.add_argument("image")
        if user != "no":
            s.add_argument("--user", type=user_area, default=user)
        return s

    command("new", cmd_new, "no").add_argument("--format", choices=sorted(FORMATS), default="360")
    command("list", cmd_list, None)
    s = command("put", cmd_put)
    s.add_argument("files", nargs="+")
    s.add_argument("--shared", action="store_true", help="read-only + system: every user area, several programs at once")
    s.add_argument("--replace", action="store_true")
    s.add_argument("--as", dest="rename", metavar="NAME.EXT")
    s = command("get", cmd_get)
    s.add_argument("patterns", nargs="*")
    s.add_argument("--to", default=".")
    s.add_argument("--text", action="store_true", help="stop at the first ^Z")
    s.add_argument("--force", action="store_true")
    command("rm", cmd_rm).add_argument("patterns", nargs="+")
    command("check", cmd_check, "no")
    a = p.parse_args(argv)
    try:
        a.fn(a)
    except DiskError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
