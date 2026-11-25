#!/usr/bin/env python3
"""Build the PC1640 floppy image: boot sector + MPMLDR + MPM.SYS (our XIOS) + a few utilities.

Needs: docker image mpm86-cpm86host, vendor/ fetched, and `python tools/build_stock.py` run
first (rebuilt kernel modules and TMP.RSP in build/stock) and `python tools/build_utils.py`
(rebuilt utilities in build/utils20).
Output: build/pc1640/mpm86-pc1640.img (360K) plus intermediate files.
--hd builds the 20 MB hard-disk image instead (build/pchd/mpm86-pchd.img; A: is the hard disk, B: the floppy).
"""
import os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cpm86, mkfloppy, mkhd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = os.path.join(ROOT, "vendor")
OUT = os.path.join(ROOT, "build", "pc1640")
STOCK = os.path.join(ROOT, "build", "stock")
UTILS = ["DIR", "TYPE", "STAT", "SDIR", "ERA", "PIP", "TOD", "SET", "ABORT", "SHOW", "MPMSTAT"]


# --test [suite]: the XIOS feeds the suite's text to the console 20 s after the timer starts (see
# AUTOTYPE.LIB). "\r" is Enter, "\x1a" is ^Z, "\x01" a 3 s pause, "\x02" + digit: the text that
# follows is typed on that console, "\x03" + digit: show that console on the screen.
# tools/test86.py --suite <name> checks the result.
SUITES = {
    "concurrency": ["ctest a\r", "ctest b\r", "ctest c\r"],
    # one block per utility: clear the screen, run it, dump the screen to a file (scr d NAME)
    # hard-disk boot (build with --hd): DIR must list the system files; SCR writes the dump to the disk
    "hdboot": ["scr c\r", "dir\r", "scr d hd1\r", "scr d done\r"],
    # screen switch only (look at the 86Box window: console 1 is shown from 20 s to about 40 s)
    "switch": ["\x031", "\x01\x01\x01\x01\x01\x01\x01", "\x030"],
    # console 0 is kept busy by SCR S (15 s, console attached) while console 1 runs commands
    "consoles": [
        "\x020", "scr c\r", "scr s\r", "\x01",
        "\x021", "user 0\r", "scr c\r", "type hello.txt\r", "scr d c1a\r",   # console 1 starts in user area 1
        "\x01\x01\x01\x01\x01\x01",
        "\x020", "scr d c0a\r",
        "\x021", "scr d c1b\r",
        "\x020", "scr d p1 1\r", "scr d done\r",     # p1: console 1's page, dumped from console 0
    ],
    # hard-disk persistence (ticket 05, build with --hd): hdp1 changes files, the host reboots the image with hdp2's
    # text (tools/test86.py --hd --suite hdpersist) which looks at the result and changes one more file
    "hdp1": ["pip copy.txt=hello.txt\r", "pip bigcopy.dat=mpm.sys\r", "era dele.txt\r", "ren new1.txt=old1.txt\r",
             "scr d done\r"],
    "hdp2": ["scr c\r", "dir *.txt\r", "scr d p2a\r", "scr c\r", "dir *.dat\r", "scr d p2b\r",
             "scr c\r", "type new1.txt\r", "scr d p2c\r", "era copy.txt\r", "scr d done2\r"],
    # hard-disk acceptance (ticket 06): the concurrency test, then file writes whose result the host verifies
    "hdfull": ["ctest a\r", "ctest b\r", "ctest c\r", "pip copy.txt=hello.txt\r", "pip bigcopy.dat=mpm.sys\r", "scr d done\r"],
    "utils": [
        "scr c\r", "type hello.txt\r", "scr d s01\r",                   # TYPE
        "scr c\r", "console\r", "scr d s02\r",                         # CONSOLE
        "dskreset\r",                                                   # DSKRESET
        "era dele.txt\r",                                               # ERA
        "ren new1.txt=old1.txt\r",                                      # REN
        "set seta.txt [ro]\r",                                          # SET
        "eraq dele2.txt\r", "y",                                        # ERAQ (asks, answer without Enter)
        "pip copy.txt=hello.txt\r",                                     # PIP
        "scr c\r", "gencmd nofile\r", "scr d s07\r",                  # GENCMD: runs and reports a missing input file
        "gendef pc360\r",                                               # GENDEF
        "ed ed1.txt\r", "i\r", "EDIT OK\r", "\x1a", "e\r",             # ED: insert a line, end
        "scr c\r", "attach ctest\r", "scr d s04\r",                    # ATTACH (nothing to attach to)
        "ctest l\r", "scr c\r", "abort ctest\r", "scr d s05\r",        # ABORT a running process
        "scr c\r", "abort ctest\r", "scr d s06\r",                     # ... and again: nothing left
        # SPOOL polls the console while it lists and quits on a pending key, so nothing may be typed
        # until it is done: "\x01" is a 3 s pause in the autotype text
        "scr c\r", "spool hello.txt\r", "\x01", "scr d s08\r",         # SPOOL
        "scr c\r", "sspool\r", "scr d s03\r",                          # SSPOOL (the spooler has finished by now)
        "scr d done\r",
    ],
}


def utils_suite_files(work, have, defn="PC360"):
    """Extra files for the utilities suite: every rebuilt utility plus the fixtures the commands work on."""
    names = {n for n, _ in have}
    out = []
    u20 = os.path.join(ROOT, "build", "utils20")
    for f in sorted(os.listdir(u20)):
        if f.lower().endswith(".cmd") and f.upper() not in names:
            out.append((f.upper(), open(os.path.join(u20, f), "rb").read()))
    text = b"HELLO FROM MPM-86\r\nSECOND LINE\r\n"
    pad = lambda b: b + b"\x1a" * (-len(b) % 128 or 128)
    out += [("HELLO.TXT", pad(text)), ("DELE.TXT", pad(b"DELETE ME\r\n")), ("DELE2.TXT", pad(b"DELETE ME TOO\r\n")),
            ("OLD1.TXT", pad(b"RENAME ME\r\n")), ("SETA.TXT", pad(b"ATTRIBUTES\r\n"))]
    out.append((defn + ".DEF", pad(open(os.path.join(work, defn + ".DEF"), "rb").read())))
    return out


def main():
    global OUT
    hd = "--hd" in sys.argv
    if hd:
        OUT = os.path.join(ROOT, "build", "pchd")
    os.makedirs(OUT, exist_ok=True)
    test = "--test" in sys.argv
    suite = "concurrency"
    if test and sys.argv.index("--test") + 1 < len(sys.argv) and not sys.argv[sys.argv.index("--test") + 1].startswith("--"):
        suite = sys.argv[sys.argv.index("--test") + 1]
    if test and suite not in SUITES:
        sys.exit("unknown test suite %r (known: %s)" % (suite, ", ".join(SUITES)))
    work = os.path.join(OUT, "work")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    text = "".join(SUITES[suite]) if test else ""
    items = [{"\r": "13", "\x1a": "26", "\x01": "1", "\x02": "2", "\x03": "3"}.get(c) or "'%s'" % c for c in text]
    auto = "autostr\tdb\t" + "".join(x + "," for x in items) + "0\r\n"
    if test and suite.startswith("hdp"):
        # both persistence phases must produce an MPM.SYS of the same size (the host swaps it into the disk
        # between the two boots), so pad the text area to a fixed length
        assert len(items) < 600, "persistence suite text too long"
        auto += "\tdb\t0\r\n" * (600 - len(items))
    open(os.path.join(work, "AUTOTYPE.LIB"), "w", newline="").write(auto)
    defn = "PCHD" if hd else "PC360"
    for f in ("XIOS.A86", "LDBIOS.A86", "BOOT.A86", defn + ".DEF"):
        cpm86.crlf(os.path.join(ROOT, "xios", f), os.path.join(work, f))
    # per-medium parameters used by XIOS, LDBIOS and the boot sector
    open(os.path.join(work, "drives.lib"), "w", newline="").write(
        ("bdrv\tdb\t80h,0\r\nnhead\tdb\t4,2\r\n" if hd else "bdrv\tdb\t0,1\r\nnhead\tdb\t2,2\r\n"))
    open(os.path.join(work, "bootcfg.lib"), "w", newline="").write("spt1\tequ\t%d\r\n" % (18 if hd else 10))
    cpm86.crlf(os.path.join(ROOT, "tests", "CTEST.A86"), os.path.join(work, "CTEST.A86"))
    cpm86.crlf(os.path.join(ROOT, "tests", "SCR.A86"), os.path.join(work, "SCR.A86"))
    s04 = os.path.join(V, "dri-src", "x", "04")
    for f in ("SYSTEM.LIB", "SYSDAT.LIB"):
        shutil.copyfile(os.path.join(s04, f), os.path.join(work, f.lower()))
    for f in ("LDMPM.H86", "LDBDOS.H86"):
        shutil.copyfile(os.path.join(s04, f), os.path.join(work, f.lower()))
    for t in ("asm86.cmd", "gencmd.cmd", "pip.cmd"):
        shutil.copyfile(os.path.join(V, "cpm86-crossdev", "src", "drtools", t), os.path.join(work, t))
    shutil.copyfile(os.path.join(V, "mpm86-21", "D1", "GENDEF.CMD"), os.path.join(work, "gendef.cmd"))
    steps = [
        "emu2 gendef.cmd %s" % defn.lower(),
        "cp %s.lib disks.lib" % defn.lower(),
        "emu2 asm86.cmd boot", "emu2 gencmd.cmd boot",
        "emu2 asm86.cmd ldbios",
        "emu2 pip.cmd mpmldr.h86=ldmpm.h86,ldbdos.h86,ldbios.h86",
        "emu2 gencmd.cmd mpmldr 8080 'code[a0400]'",
        "emu2 asm86.cmd xios", "emu2 gencmd.cmd xios 8080",
        "mv xios.cmd xios.mpm",
        "emu2 asm86.cmd ctest", "emu2 gencmd.cmd ctest 8080",
        "emu2 asm86.cmd scr", "emu2 gencmd.cmd scr 8080",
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
    for n, d in (("bdos", "01"), ("sup", "02"), ("rtm", "02"), ("mem", "02"), ("cio", "02"), ("sysdat", "02")):
        shutil.copyfile(os.path.join(STOCK, d, n + ".mpm"), os.path.join(mods, n.upper() + ".MPM"))
    shutil.copyfile(os.path.join(STOCK, "05", "tmp.rsp"), os.path.join(mods, "TMP.RSP"))
    shutil.copyfile(os.path.join(STOCK, "05", "clock.rsp"), os.path.join(mods, "CLOCK.RSP"))
    own_rsp = os.path.join(ROOT, "build", "utils20", "mpmstat.rsp")   # rebuilt MPMSTAT RSP (tools/build_utils.py)
    if not os.path.exists(own_rsp):
        sys.exit("build/utils20/mpmstat.rsp missing: run tools/build_utils.py first")
    shutil.copyfile(own_rsp, os.path.join(mods, "MPMSTAT.RSP"))
    rsps = "CLOCK,MPMSTAT,TMP"
    shutil.copyfile(os.path.join(work, "xios.mpm"), os.path.join(mods, "XIOS.MPM"))
    shutil.copyfile(os.path.join(V, "mpm86-21", "D2", "GENSYS.CMD"), os.path.join(mods, "GENSYS.CMD"))
    mpmsys = os.path.join(OUT, "MPM.SYS")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gensys.py"), "--modules", mods,
                        "--rsps", rsps, "--start", "1008", "--consoles", "2", "--printers", "1",
                        "--ticks", "32", "--sysdrive", "A", "--tmpdrive", "A", "--partition", "2000:1000", "--partition", "3000:1000", "--partition", "4000:1000", "--partition", "5000:1000", "--partition", "6000:1000", "--partition", "7000:1000", "--partition", "8000:1000", "--partition", "9000:1000", "--out", mpmsys],
                       capture_output=True, text=True)
    open(os.path.join(OUT, "gensys.log"), "w").write(r.stdout + r.stderr)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-500:]); sys.exit("GENSYS failed")
    print([l for l in r.stdout.split("\n") if "Operating System" in l])

    files = [("MPM.SYS", open(mpmsys, "rb").read())]
    for u in UTILS:
        p = os.path.join(ROOT, "build", "utils20", u.lower() + ".cmd")   # rebuilt utilities (tools/build_utils.py)
        if not os.path.exists(p):
            sys.exit("build/utils20/%s.cmd missing: run tools/build_utils.py first" % u.lower())
        files.append((u + ".CMD", open(p, "rb").read()))
    files.append(("CTEST.CMD", open(os.path.join(work, "ctest.cmd"), "rb").read()))
    files.append(("SCR.CMD", open(os.path.join(work, "scr.cmd"), "rb").read()))
    if test and ((suite in ("utils", "consoles") and not hd) or suite.startswith("hdp") or suite == "hdfull"):
        files += utils_suite_files(work, files, defn)
    tag = "pchd" if hd else "pc1640"
    img = os.path.join(OUT, "mpm86-%s-test.img" % tag if test and suite == "concurrency"
                       else "mpm86-%s-%s.img" % (tag, suite) if test else "mpm86-%s.img" % tag)
    used = (mkhd if hd else mkfloppy).build(img, open(os.path.join(work, "boot.cmd"), "rb").read(),
                          open(os.path.join(work, "mpmldr.cmd"), "rb").read(), files)
    print("wrote", img, "blocks used", used, "of", (mkhd if hd else mkfloppy).NBLOCKS)


if __name__ == "__main__":
    main()
