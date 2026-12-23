#!/usr/bin/env python3
"""Make patched copies of programs that do not run properly under MP/M-86 as they are.

    python tools/patch_apps.py [NAME ...]        drc, rogue, sc2, tp3; the default is every one whose folder is there

The original is read from build/apps/NAME and left as it is; the patched copy is written beside it
(ROGUEM.CMD, SC2M.CMD, TURBOM.CMD).
Digital Research C is a set of programs that call each other by name, so its patched copy is a whole folder:
build/apps/drc_1-32 is copied to build/apps/drc_mpm. The programs are not part of this repository, and a copy is patched only when the bytes
at each place are exactly those of the version that was examined. Why each patch is needed, and what was tried:
docs/research/real-software.md.
"""
import os, shutil, stat, sys

APPS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "apps")
HEADER = 128                                  # a .CMD file's header; the offsets below are into the code after it

# name: (original, patched copy, [(offset, expected hex, new hex)] [, header size: 0 when the offsets are into the file])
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
    # Turbo Pascal 3.00B: the header of TURBO.CMD asks for up to C000h paragraphs (768K) for its data group, which
    # the loader gives it: all eight partitions. The copy asks for 2000h (128K), the offsets are into the file.
    "tp3": ("TURBO.CMD", "TURBOM.CMD", [(0x10, "00c0", "0020")], 0),
}


# Digital Research C 1.32. Two faults, both because it expects more of the system than MP/M-86 2.0 does:
#  "drive"  it asks which drive it was loaded from, but under MP/M reads the answer as counting from A: = 0.
#           MP/M-86 2.0 counts from A: = 1 (0 = not given), so it looked for its next stage on A:. The patch makes
#           the "is this MP/M?" test fail, which leaves the reading that is right.
#  "probe"  it checks that its segment references were relocated; MP/M-86 does not relocate, and these programs
#           have nothing else to relocate, so it only said "You must link with LINK86 V1.2 or later". The patch
#           stores the non-zero value the loader would have. (DRC861 relocates itself and needs no such patch.)
def _drive(at):
    return (at, "80fc11", "80fcff")


def _probe(at):
    return (at, "b90000e301", "b90100e301")


# name: (original folder, patched folder, {file: (header size, patches)})
FOLDERS = {
    "drc": ("drc_1-32", "drc_mpm", {
        "DRC.CMD": (HEADER, [_drive(0x123), _probe(0x1F0)]),
        "DRC860.CMD": (HEADER, [_drive(0x147)]),
        "DRC861.CMD": (HEADER, [_drive(0x12C)]),
        "DRC862.CMD": (HEADER, [_drive(0x0B3), _probe(0x1F0)]),
        "DRCRPP.CMD": (HEADER, [_drive(0x0B3), _probe(0x180)]),
        # the small-model library, so that the programs you compile run: they have nothing to relocate either.
        # Offsets are into the file: the check itself, then the checksum of the object record that holds it.
        "CLEARS.L86": (0, [(0x1CE9, "b90000e301c3", "b900009090c3"), (0x1D63, "ad", "71")])}),
}


def patched(data, patches, header=HEADER):
    """-> DATA with the patches made. ValueError if the bytes at a place are not the expected ones."""
    out = bytearray(data)
    for off, old, new in patches:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        if len(old) != len(new):
            raise ValueError("patch at %04X changes the length" % off)
        at = header + off
        if bytes(out[at:at + len(old)]) != old:
            raise ValueError("this is not the version the patch was made for (offset %04X)" % off)
        out[at:at + len(old)] = new
    return bytes(out)


def patch_folder(name):
    """Copy the program's folder with its files patched. -> False if nothing was written because of an error."""
    source, target, files = FOLDERS[name]
    source, target = os.path.join(APPS, source), os.path.join(APPS, target)
    try:                                      # all of it first: a wrong version must not leave half a copy
        made = {f: patched(open(os.path.join(source, f), "rb").read(), patches, header)
                for f, (header, patches) in files.items()}
    except (OSError, ValueError) as e:
        print("%s: %s" % (name, e))
        return False
    os.makedirs(target, exist_ok=True)
    for f in os.listdir(source):
        out = os.path.join(target, f)
        if os.path.exists(out):
            os.chmod(out, stat.S_IREAD | stat.S_IWRITE)
        if f in made:
            open(out, "wb").write(made[f])
        else:
            shutil.copyfile(os.path.join(source, f), out)
    print("%s: %s written (%d files patched)" % (name, target, len(made)))
    return True


def main(argv=None):
    names = sys.argv[1:] if argv is None else argv
    known = sorted(list(PATCHES) + list(FOLDERS))
    unknown = [n for n in names if n not in known]
    if unknown:
        sys.exit("no patch for %s (known: %s)" % (", ".join(unknown), ", ".join(known)))
    failed = False
    for name in names or known:
        if name in FOLDERS:
            if os.path.isdir(os.path.join(APPS, FOLDERS[name][0])):
                failed |= not patch_folder(name)
            else:
                print("%s: no folder build/apps/%s, skipped" % (name, FOLDERS[name][0]))
                failed |= bool(names)
            continue
        original, copy, patches = PATCHES[name][:3]
        path = os.path.join(APPS, name, original)
        if not os.path.exists(path):
            print("%s: no %s, skipped" % (name, path))
            failed |= bool(names)
            continue
        try:
            data = patched(open(path, "rb").read(), patches, *PATCHES[name][3:])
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
