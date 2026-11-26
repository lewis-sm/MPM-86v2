#!/usr/bin/env python3
"""Rebuild the stock MP/M-86 2.0 modules from vendor/dri-src/x/NN with DRI's ASM86/GENCMD/PIP
under emu2 (Docker image mpm86-cpm86host), and compare each output with the shipped binary.

Usage: build_stock.py [--out build/stock] [--disk 01 02 04 05]
Replaces DRI's MKALL.SUB (the vax/xref86 listing steps are dropped).
"""
import argparse, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "vendor", "dri-src", "x")
TOOLS = os.path.join(ROOT, "vendor", "cpm86-crossdev", "src", "drtools")
IMAGE = "mpm86-cpm86host"


def module(name, ext, model=""):
    """asm86 NAME; gencmd NAME [model]; rename NAME.CMD to NAME.EXT"""
    g = f"emu2 gencmd.cmd {name} {model}".strip()
    return [f"emu2 asm86.cmd {name}", g, f"rm -f {name}.{ext}", f"mv {name}.cmd {name}.{ext}"]


# disk -> (shell steps, [(built file, shipped file)])
DISKS = {
    "01": (module("bdos", "mpm"), [("bdos.mpm", "BDOS.MPM")]),
    "02": (sum([module(n, "mpm") for n in ("sup", "rtm", "mem", "cio", "sysdat")], []),
           [(f"{n}.mpm", f"{n.upper()}.MPM") for n in ("sup", "rtm", "mem", "cio", "sysdat")]),
    "04": (module("xios", "mpm", "8080") +
           [f"emu2 asm86.cmd {n}" for n in ("ldmpm", "ldbdos", "ldbios")] +
           ["emu2 pip.cmd mpmldr.h86=ldmpm.h86,ldbdos.h86,ldbios.h86",
            "emu2 gencmd.cmd mpmldr 8080 'code[a0400]'"],
           [("xios.mpm", "XIOS.MPM"), ("ldmpm.h86", "LDMPM.H86"), ("ldbdos.h86", "LDBDOS.H86"),
            ("ldbios.h86", "LDBIOS.H86"), ("mpmldr.h86", "MPMLDR.H86"), ("mpmldr.cmd", "MPMLDR.CMD")]),
    "05": (module("tmp", "rsp") + module("echo", "rsp") + module("clock", "rsp") +
           [f"emu2 asm86.cmd {n}; emu2 gencmd.cmd {n}" for n in ("submit", "random")],
           [("tmp.rsp", "TMP.RSP"), ("echo.rsp", "ECHO.RSP"), ("clock.rsp", "CLOCK.RSP"),
            ("submit.cmd", "SUBMIT.CMD"), ("random.cmd", "RANDOM.CMD")]),
}


# kernel modules include files that live on other source disks (disk 03 holds the shared ones)
EXTRA = {"02": ["03"]}


# The only differences from the shipped files that still count as success (docs/research/cpm86-host-provenance.md).
# The disk 02 .MPM files in the archive are truncated stubs: only their 128-byte CMD header can be compared.
STUBS = {"sup.mpm", "rtm.mpm", "mem.mpm", "cio.mpm", "sysdat.mpm"}
# offset: (our byte, shipped byte); the shipped file has CP/M filler in uninitialised padding
PADDING = {"mpmldr.cmd": {0xF8B: (0x00, 0xE5)}}


def verdict(name, built, shipped):
    """-> (ok, description) for the bytes of one rebuilt file against the shipped one."""
    if built == shipped:
        return True, "identical to shipped"
    if name in STUBS and len(built) > len(shipped) and built[:128] == shipped[:128]:
        return True, "same header as the shipped stub (no complete 2.0 reference)"
    diff = {i: (x, y) for i, (x, y) in enumerate(zip(built, shipped)) if x != y}
    if len(built) == len(shipped) and diff == PADDING.get(name):
        return True, "differs only in known padding from shipped"
    return False, f"DIFFERS ({len(built)} vs {len(shipped)} bytes, {len(diff)} differing) from shipped"


def docker(*a, **kw):
    return subprocess.run(["docker", *a], env=dict(os.environ, MSYS_NO_PATHCONV="1"), **kw)


def build(disk, outdir):
    steps, outs = DISKS[disk]
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, "w")
        shutil.copytree(os.path.join(SRC, disk), w, copy_function=shutil.copyfile)
        for x in EXTRA.get(disk, []):
            for f in os.listdir(os.path.join(SRC, x)):
                if not os.path.exists(os.path.join(w, f)):
                    shutil.copyfile(os.path.join(SRC, x, f), os.path.join(w, f))
        for f in os.listdir(w):  # remove shipped outputs so we know they are ours
            if f.lower().endswith((".mpm", ".rsp", ".h86", ".lst", ".sym")) or f in ("MPMLDR.CMD", "SUBMIT.CMD", "RANDOM.CMD"):
                os.remove(os.path.join(w, f))
        for t in ("asm86.cmd", "gencmd.cmd", "pip.cmd"):
            shutil.copyfile(os.path.join(TOOLS, t), os.path.join(w, t))
        script = "\n".join(steps) + "\n"
        open(os.path.join(w, "build.sh"), "w", newline="\n").write(script)
        cid = docker("create", "-t", "-w", "/work", IMAGE, "sh", "build.sh",
                     capture_output=True, text=True).stdout.strip()
        try:
            docker("cp", w + os.sep + ".", cid + ":/work", check=True)
            r = docker("start", "-a", cid, capture_output=True, text=True)
            log = r.stdout.replace("\r", "")
            bad = [l for l in log.split("\n") if "NUMBER OF ERRORS" in l and "ERRORS:   0." not in l]
            dest = os.path.join(outdir, disk)
            os.makedirs(dest, exist_ok=True)
            open(os.path.join(dest, "build.log"), "w").write(log)
            docker("cp", cid + ":/work/.", dest, check=True)
        finally:
            docker("rm", "-f", cid, capture_output=True)
    ok = True
    if bad:
        print(f"  assembler errors: {bad}")
        ok = False
    for built, shipped in outs:
        b, s = os.path.join(dest, built), os.path.join(SRC, disk, shipped)
        if not os.path.exists(b):
            print(f"  {built}: NOT BUILT"); ok = False
        else:
            good, what = verdict(built, open(b, "rb").read(), open(s, "rb").read())
            print(f"  {built}: {what} {shipped}")
            ok &= good
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "stock"))
    ap.add_argument("--disk", nargs="*", default=list(DISKS))
    a = ap.parse_args()
    res = {}
    for d in a.disk:
        print(f"disk {d}:")
        res[d] = build(d, a.out)
    sys.exit(0 if all(res.values()) else 1)


if __name__ == "__main__":
    main()
