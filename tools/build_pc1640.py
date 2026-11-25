#!/usr/bin/env python3
"""Build the PC1640 floppy image: boot sector + MPMLDR + MPM.SYS (our XIOS) + a few utilities.

Needs: docker image mpm86-cpm86host, vendor/ fetched, and `python tools/build_stock.py` run
first (provides the rebuilt kernel modules and TMP.RSP in build/stock).
Output: build/pc1640/mpm86-pc1640.img (360K) plus intermediate files.
"""
import os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cpm86, mkfloppy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = os.path.join(ROOT, "vendor")
OUT = os.path.join(ROOT, "build", "pc1640")
STOCK = os.path.join(ROOT, "build", "stock")
UTILS = ["DIR", "TYPE", "STAT", "SDIR", "ERA", "PIP", "TOD", "SET", "ABORT", "SHOW", "MPMSTAT"]


# --test: the XIOS feeds these lines to the console 20 s after the timer starts (see AUTOTYPE.LIB)
TEST_LINES = ["ctest a", "ctest b", "ctest c"]


def main():
    test = "--test" in sys.argv
    kernel = "20"
    if "--kernel" in sys.argv:
        kernel = sys.argv[sys.argv.index("--kernel") + 1]   # "20" rebuilt 2.0, "21" prebuilt 2.1 (D2)
    work = os.path.join(OUT, "work")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    text = "\r".join(TEST_LINES) + "\r" if test else ""
    items = ["13" if c == "\r" else "'%s'" % c for c in text]
    auto = "autostr\tdb\t" + "".join(x + "," for x in items) + "0\r\n"
    open(os.path.join(work, "AUTOTYPE.LIB"), "w", newline="").write(auto)
    for f in ("XIOS.A86", "LDBIOS.A86", "BOOT.A86", "PC360.DEF"):
        cpm86.crlf(os.path.join(ROOT, "xios", f), os.path.join(work, f))
    cpm86.crlf(os.path.join(ROOT, "tests", "CTEST.A86"), os.path.join(work, "CTEST.A86"))
    s04 = os.path.join(V, "dri-src", "x", "04")
    for f in ("SYSTEM.LIB", "SYSDAT.LIB"):
        shutil.copyfile(os.path.join(s04, f), os.path.join(work, f.lower()))
    for f in ("LDMPM.H86", "LDBDOS.H86"):
        shutil.copyfile(os.path.join(s04, f), os.path.join(work, f.lower()))
    for t in ("asm86.cmd", "gencmd.cmd", "pip.cmd"):
        shutil.copyfile(os.path.join(V, "cpm86-crossdev", "src", "drtools", t), os.path.join(work, t))
    shutil.copyfile(os.path.join(V, "mpm86-21", "D1", "GENDEF.CMD"), os.path.join(work, "gendef.cmd"))
    steps = [
        "emu2 gendef.cmd pc360",
        "emu2 asm86.cmd boot", "emu2 gencmd.cmd boot",
        "emu2 asm86.cmd ldbios",
        "emu2 pip.cmd mpmldr.h86=ldmpm.h86,ldbdos.h86,ldbios.h86",
        "emu2 gencmd.cmd mpmldr 8080 'code[a0400]'",
        "emu2 asm86.cmd xios", "emu2 gencmd.cmd xios 8080",
        "mv xios.cmd xios.mpm",
        "emu2 asm86.cmd ctest", "emu2 gencmd.cmd ctest 8080",
    ]
    log = cpm86.run(work, steps)
    open(os.path.join(OUT, "build.log"), "w").write(log)
    errs = [l for l in log.split("\n") if "NUMBER OF ERRORS" in l and "ERRORS:   0." not in l]
    errs += [l for l in log.split("\n") if "ERROR NO" in l]
    if errs:
        print("\n".join(errs)); sys.exit("assembly errors, see build/pc1640/build.log")

    # GENSYS
    mods = os.path.join(OUT, "gensys-in")
    shutil.rmtree(mods, ignore_errors=True)
    os.makedirs(mods)
    if kernel == "20":
        for n, d in (("bdos", "01"), ("sup", "02"), ("rtm", "02"), ("mem", "02"), ("cio", "02"), ("sysdat", "02")):
            shutil.copyfile(os.path.join(STOCK, d, n + ".mpm"), os.path.join(mods, n.upper() + ".MPM"))
        shutil.copyfile(os.path.join(STOCK, "05", "tmp.rsp"), os.path.join(mods, "TMP.RSP"))
        shutil.copyfile(os.path.join(STOCK, "05", "clock.rsp"), os.path.join(mods, "CLOCK.RSP"))
        rsps = ["CLOCK", "TMP"]
        own_rsp = os.path.join(ROOT, "build", "utils20", "mpmstat.rsp")   # rebuilt 2.0 MPMSTAT RSP (tools/build_utils.py)
        if os.path.exists(own_rsp):
            shutil.copyfile(own_rsp, os.path.join(mods, "MPMSTAT.RSP"))
            rsps = ["CLOCK", "MPMSTAT", "TMP"]
        rsps = ",".join(rsps)
    else:
        d2 = os.path.join(V, "mpm86-21", "D2")
        for n in ("BDOS", "SUP", "RTM", "MEM", "CIO", "SYSDAT"):
            shutil.copyfile(os.path.join(d2, n + ".MPM"), os.path.join(mods, n + ".MPM"))
        for r in ("MPMSTAT.RSP", "SHELL.RSP"):
            shutil.copyfile(os.path.join(d2, r), os.path.join(mods, r))
        shutil.copyfile(os.path.join(STOCK, "05", "clock.rsp"), os.path.join(mods, "CLOCK.RSP"))
        rsps = "CLOCK,MPMSTAT,SHELL"
    shutil.copyfile(os.path.join(work, "xios.mpm"), os.path.join(mods, "XIOS.MPM"))
    shutil.copyfile(os.path.join(V, "mpm86-21", "D2", "GENSYS.CMD"), os.path.join(mods, "GENSYS.CMD"))
    mpmsys = os.path.join(OUT, "MPM.SYS")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gensys.py"), "--modules", mods,
                        "--rsps", rsps, "--start", "1008", "--consoles", "1", "--printers", "1",
                        "--ticks", "32", "--sysdrive", "A", "--tmpdrive", "A", "--partition", "2000:1000", "--partition", "3000:1000", "--partition", "4000:1000", "--partition", "5000:1000", "--partition", "6000:1000", "--partition", "7000:1000", "--partition", "8000:1000", "--partition", "9000:1000", "--out", mpmsys],
                       capture_output=True, text=True)
    open(os.path.join(OUT, "gensys.log"), "w").write(r.stdout + r.stderr)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-500:]); sys.exit("GENSYS failed")
    print([l for l in r.stdout.split("\n") if "Operating System" in l])

    files = [("MPM.SYS", open(mpmsys, "rb").read())]
    d1 = os.path.join(V, "mpm86-21", "D1")
    for u in UTILS:
        p = os.path.join(d1, u + ".CMD")
        own = os.path.join(ROOT, "build", "utils20", u.lower() + ".cmd")   # rebuilt 2.0 utilities (tools/build_utils.py)
        if kernel == "20" and os.path.exists(own):
            p = own
            print("  using rebuilt 2.0", u)
        if os.path.exists(p):
            files.append((u + ".CMD", open(p, "rb").read()))
    files.append(("CTEST.CMD", open(os.path.join(work, "ctest.cmd"), "rb").read()))
    img = os.path.join(OUT, "mpm86-pc1640-test.img" if test else "mpm86-pc1640.img")
    used = mkfloppy.build(img, open(os.path.join(work, "boot.cmd"), "rb").read(),
                          open(os.path.join(work, "mpmldr.cmd"), "rb").read(), files)
    print("wrote", img, "blocks used", used, "of", mkfloppy.NBLOCKS)


if __name__ == "__main__":
    main()
