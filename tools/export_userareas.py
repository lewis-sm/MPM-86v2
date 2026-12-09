#!/usr/bin/env python3
"""Copy the files of the user areas of a disk image out to host folders, one folder for each area.

    python tools/export_userareas.py IMAGE [--to DIR] [--user N]... [--name N=NAME]... [--skip PATTERN]... [--force]

Each area N goes to DIR/NAME (NAME is given by --name N=NAME, else userNN). A folder gets a file ".shared" listing
the files that are read-only and system in the image (so building with the folder, or importing it with
`cpmdisk.py put`, gives them those attributes back) and a marker ".manifest-only", which tells
tools/build_pc1640.py not to put the folder into user area 0 of the ordinary hard-disk build (the image manifest,
docs/image-manifest.md, names it instead). The files are exactly what the image holds, last record included.

--skip leaves out files matching a CP/M-style pattern (*.CMD, MPM.SYS); it applies to every area exported.
DIR defaults to build/apps, which is git-ignored: these are other people's programs.
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cpmdisk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKER = ".manifest-only"
MARKER_TEXT = ("This folder was exported from a disk image by tools/export_userareas.py.\n"
               "The ordinary hard-disk build does not install it into user area 0;\n"
               "an image manifest (docs/image-manifest.md) names it and the area it goes to.\n")


def shared_names(vol, user):
    """{NAME.EXT} of the files in USER that are read-only and system in the image."""
    out = set()
    for (u, name), ents in vol.files().items():
        if u == user and ents[0][9] & 0x80 and ents[0][10] & 0x80:
            out.add(name)
    return out


def export(img_path, to, users=None, names=None, skip=(), force=False, say=print):
    """-> [(user, folder, files, shared)] for the areas written."""
    vol = cpmdisk.load(img_path)
    areas = sorted({u for u, _ in vol.files()})
    if users:
        areas = [u for u in users if u in areas]
    names = names or {}
    done = []
    for user in areas:
        files = sorted(n for u, n in vol.files() if u == user
                       and not any(cpmdisk.matches(n, p) for p in skip))
        if not files:
            continue
        folder = os.path.join(to, names.get(user, "user%02d" % user))
        if os.path.isdir(folder) and os.listdir(folder) and not force:
            raise cpmdisk.DiskError("%s already exists and is not empty (--force writes into it)" % folder)
        os.makedirs(folder, exist_ok=True)
        shared = shared_names(vol, user)
        for n in files:
            open(os.path.join(folder, cpmdisk.safe_host_name(n)), "wb").write(vol.read(n, user))
        listing = sorted(n for n in files if n in shared)
        if listing:
            open(os.path.join(folder, ".shared"), "w", newline="\n").write("\n".join(listing) + "\n")
        open(os.path.join(folder, MARKER), "w", newline="\n").write(MARKER_TEXT)
        say("user %2d -> %s: %d files, %d shared" % (user, folder, len(files), len(listing)))
        done.append((user, folder, files, listing))
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--to", default=os.path.join(ROOT, "build", "apps"), metavar="DIR")
    ap.add_argument("--user", type=int, action="append", metavar="N", help="only this user area (repeatable)")
    ap.add_argument("--name", action="append", default=[], metavar="N=NAME", help="folder name for user area N")
    ap.add_argument("--skip", action="append", default=[], metavar="PATTERN")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    names = {}
    for item in a.name:
        n, _, name = item.partition("=")
        if not n.isdigit() or not name or any(c in name for c in "/\\"):
            ap.error("--name wants N=NAME, for example 3=sc2")
        names[int(n)] = name
    try:
        done = export(a.image, a.to, a.user, names, a.skip, a.force)
    except cpmdisk.DiskError as e:
        sys.exit(str(e))
    if not done:
        sys.exit("nothing to export")


if __name__ == "__main__":
    main()
