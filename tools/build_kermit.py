#!/usr/bin/env python3
"""Build CP/M-86 Kermit-86 2.9 for the PC's COM ports under MP/M-86 (docs/kermit.md).

    python tools/build_kermit.py [--src DIR] [--out FILE]

DIR (default build/apps/kermit) holds Columbia's portable modules C86KER/CMD/FIL/PRO/TRM/UTL.A86, which are
yours to supply; the machine module is ours, kermit/C86XPC.A86. The one change made to the portable modules:
every `int bdos` becomes `call dosys`, because MP/M-86 does not keep SI, DI and BP across a system call.
Writes FILE (default KERMITPC.CMD in DIR). Needs the Docker image the other builds use.
"""
import argparse, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cpm86

MODULE = os.path.join(ROOT, "kermit", "C86XPC.A86")
PORTABLE = ("C86KER", "C86CMD", "C86FIL", "C86PRO", "C86TRM", "C86UTL")
WORK = os.path.join(ROOT, "build", "kermit")


def source(path):
    """-> a CP/M source file's text: no end-of-file padding, CRLF line ends."""
    data = open(path, "rb").read().split(b"\x1a")[0].replace(b"\0", b"")
    return data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.join(ROOT, "build", "apps", "kermit"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    missing = [n + ".A86" for n in PORTABLE if not os.path.isfile(os.path.join(a.src, n + ".A86"))]
    if missing:
        sys.exit("%s: missing %s (Columbia's CP/M-86 Kermit sources, see docs/kermit.md)" % (a.src, ", ".join(missing)))
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    calls = 0
    for n in PORTABLE:
        text, k = re.subn(rb"(?im)^([^;'\r\n]*?)\bint([ \t]+)bdos\b", rb"\1call\2dosys",
                          source(os.path.join(a.src, n + ".A86")))
        calls += k
        open(os.path.join(WORK, n + ".A86"), "wb").write(text)
    open(os.path.join(WORK, "C86XXX.A86"), "wb").write(source(MODULE))
    for t in ("asm86.cmd", "gencmd.cmd"):
        shutil.copyfile(os.path.join(ROOT, "vendor", "cpm86-crossdev", "src", "drtools", t), os.path.join(WORK, t))
    log = cpm86.run(WORK, ["emu2 asm86.cmd c86ker", "emu2 gencmd.cmd c86ker"])
    open(os.path.join(WORK, "build.log"), "w").write(log)
    made = {f.lower(): f for f in os.listdir(WORK)}
    if not re.search(r"NUMBER OF ERRORS:\s+0\.", log) or "c86ker.cmd" not in made:
        print(log)
        sys.exit("assembly failed, see build/kermit/build.log and the listing in build/kermit")
    out = a.out or os.path.join(a.src, "KERMITPC.CMD")
    shutil.copyfile(os.path.join(WORK, made["c86ker.cmd"]), out)
    print("%d system calls rerouted; wrote %s (%d bytes)" % (calls, out, os.path.getsize(out)))


if __name__ == "__main__":
    main()
