#!/usr/bin/env python3
"""Make patched copies of programs that do not run properly under MP/M-86 as they are.

    python tools/patch_apps.py [NAME ...]        rogue, sc2; the default is every one whose folder is there

The original is read from build/apps/NAME and left as it is; the patched copy is written beside it
(ROGUEM.CMD, SC2M.CMD). The programs are not part of this repository, and a copy is patched only when the bytes
at each place are exactly those of the version that was examined. Why each patch is needed, and what was tried:
docs/research/real-software.md.
"""
import os, sys

APPS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "apps")
HEADER = 128                                  # a .CMD file's header; the offsets below are into the code after it

# name: (original, patched copy, [(offset, expected hex, new hex)])
PATCHES = {
    # Rogue: its set-user routine reads its argument through BP after a BDOS call, and MP/M-86 does not preserve
    # BP, so it looked for its overlays in the wrong user area ("Error 10 loading overlay: init"). The new
    # routine pushes the argument before the call and pops it after.
    "rogue": ("ROGUE.CMD", "ROGUEM.CMD", [
        (0xD8E8, "558bec5657" "b120b2ffcde0" "a20c38" "8a5604" "80faff" "7404" "b120cde0" "5f5e5dc3",
                 "558bec5657" "ff7604" "b120b2ffcde0" "a20c38" "5a" "b120cde0" "5f5e5dc3" "90909090")]),
    # SuperCalc 2: it asks for all memory, again and again, which MP/M-86 grants until none is left for the
    # other consoles. The copy asks for 128K blocks, three at most.
    "sc2": ("SC2.CMD", "SC2M.CMD", [
        (0x06EC, "08", "03"),                 # the starting block count
        (0x7D0E, "b8ffff", "b80020"),         # ask for 128K at most
        (0x7D6B, "83fb10", "83fb06")]),       # three blocks, not eight
}


def patched(data, patches):
    """-> DATA with the patches made. ValueError if the bytes at a place are not the expected ones."""
    out = bytearray(data)
    for off, old, new in patches:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        if len(old) != len(new):
            raise ValueError("patch at %04X changes the length" % off)
        at = HEADER + off
        if bytes(out[at:at + len(old)]) != old:
            raise ValueError("this is not the version the patch was made for (offset %04X)" % off)
        out[at:at + len(old)] = new
    return bytes(out)


def main(argv=None):
    names = sys.argv[1:] if argv is None else argv
    unknown = [n for n in names if n not in PATCHES]
    if unknown:
        sys.exit("no patch for %s (known: %s)" % (", ".join(unknown), ", ".join(sorted(PATCHES))))
    failed = False
    for name in names or sorted(PATCHES):
        original, copy, patches = PATCHES[name]
        path = os.path.join(APPS, name, original)
        if not os.path.exists(path):
            print("%s: no %s, skipped" % (name, path))
            failed |= bool(names)
            continue
        try:
            data = patched(open(path, "rb").read(), patches)
        except ValueError as e:
            print("%s: %s: %s" % (name, original, e))
            failed = True
            continue
        out = os.path.join(APPS, name, copy)
        same = os.path.exists(out) and open(out, "rb").read() == data
        open(out, "wb").write(data)
        print("%s: %s %s" % (name, copy, "unchanged" if same else "written"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
