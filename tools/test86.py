#!/usr/bin/env python3
"""Unattended tests on the 86Box PC1640.

Build a test image first (`python tools/build_pc1640.py --test [suite]`). The XIOS of that
image types the suite's commands itself (AUTOTYPE.LIB), so no keystrokes are injected and no window
focus is needed. Programs leave their results as files on the floppy; this script boots a throwaway
copy of the image in 86Box, polls the copy until the suite's end marker file appears (or the
timeout), stops 86Box, and judges the files.

  concurrency (default)  CTEST A/B/C: two processes at once; verdict in RESULT.TXT, exit 0 only on PASS
  utils                  every rebuilt utility is run; one PASS/FAIL line each, exit 0 only if all pass
  consoles               two consoles: console 1 works while console 0 is held; screens stay apart

Usage: test86.py [--suite concurrency|utils] [--image PATH] [--timeout S] [--keep-open]
"""
import argparse, glob, os, re, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACK, BLOCK, DIR_OFF = 4608, 2048, 2 * 4608      # floppy; --hd switches to the hard-disk layout (tools/mkhd.py)
PTR, NDIR = 1, 64                                 # bytes per block pointer, directory entries


def find_86box():
    if os.environ.get("MPM_86BOX"):
        return os.environ["MPM_86BOX"]
    pats = [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\86Box*\86Box.exe"),
            r"C:\Program Files\86Box\86Box.exe", r"C:\Program Files (x86)\86Box\86Box.exe"]
    for p in pats:
        hit = glob.glob(p)
        if hit:
            return hit[0]
    sys.exit("86Box.exe not found; set MPM_86BOX")


# ------------------------------------------------------------ reading the CP/M image

def dir_entries(img, name):
    """Directory entries (32-byte) of NAME.EXT for user 0, sorted by extent."""
    base, _, ext = name.upper().partition(".")
    want = base.ljust(8).encode() + ext.ljust(3).encode()
    ents = []
    for i in range(NDIR):
        e = img[DIR_OFF + i * 32:DIR_OFF + i * 32 + 32]
        # compare without the attribute bits (bit 7 of the name/type characters)
        if len(e) == 32 and e[0] == 0 and bytes(c & 0x7F for c in e[1:12]) == want:
            ents.append(e)
    ents.sort(key=lambda e: e[12] + 32 * e[14])
    return ents


def read_file(img, name):
    """Contents of NAME.EXT, or None if the file is not on the disk."""
    ents = dir_entries(img, name)
    if not ents:
        return None
    data = b""
    for e in ents:
        recs = e[15]
        blocks = [b for b in (e[16:32] if PTR == 1 else [e[16 + k] | e[17 + k] << 8 for k in range(0, 16, 2)]) if b]
        chunk = b"".join(img[DIR_OFF + b * BLOCK:DIR_OFF + (b + 1) * BLOCK] for b in blocks)
        data += chunk[:recs * 128] if recs < 128 else chunk
    return data


def text_of(data):
    return data.split(b"\x1a")[0].decode("latin1") if data is not None else None


def screen(img, name):
    """Text of a screen dump written by SCR D, or None."""
    d = read_file(img, name + ".TXT")
    return None if d is None else text_of(d)


# ------------------------------------------------------------ the utilities suite

def check_utils(img):
    """-> list of (utility, ok, detail)"""
    res = []
    has = lambda n: bool(dir_entries(img, n))

    def add(name, ok, detail=""):
        res.append((name, bool(ok), detail))

    def shows(dump, *needles, absent=()):
        t = screen(img, dump)
        if t is None:
            return False, f"no screen dump {dump} (not reached)"
        low = t.lower()
        miss = [n for n in needles if n.lower() not in low]
        extra = [n for n in absent if n.lower() in low]
        rows = [l for l in t.split("\r\n") if l.strip()]
        shown = " | ".join(rows[-4:])
        if miss or extra:
            return False, f"missing {miss} unexpected {extra}; screen: {shown}"
        return True, ""

    add("TYPE", *shows("S01", "HELLO FROM MPM-86", "SECOND LINE"))
    add("CONSOLE", *shows("S02", "Console ="))
    add("ERA", not has("DELE.TXT") and has("HELLO.TXT"), "DELE.TXT still on the disk" if has("DELE.TXT") else "")
    new1 = read_file(img, "NEW1.TXT")
    add("REN", new1 is not None and b"RENAME ME" in new1 and not has("OLD1.TXT"),
        "NEW1.TXT missing or OLD1.TXT still there" if new1 is None or has("OLD1.TXT") else "")
    seta = dir_entries(img, "SETA.TXT")
    add("SET", seta and seta[0][9] & 0x80, "read-only bit not set on SETA.TXT")
    add("ERAQ", not has("DELE2.TXT"), "DELE2.TXT still on the disk")
    hello, copy = read_file(img, "HELLO.TXT"), read_file(img, "COPY.TXT")
    add("PIP", copy is not None and text_of(copy) == text_of(hello), "COPY.TXT missing or different")
    # The MP/M GENCMD reads DRI's own H86 record format (written by DRI's VAX `h86` tool); our pipeline
    # produces plain Intel hex (OH86), which it does not convert. So it is only checked for running and
    # reporting a missing input file.
    add("GENCMD", *shows("S07", "CANNOT OPEN SOURCE"))
    ref = os.path.join(ROOT, "build", "pc1640", "work", "pc360.lib")
    lib = read_file(img, "PC360.LIB")
    want = open(ref, "rb").read().replace(b"\r\n", b"\n") if os.path.exists(ref) else None
    got = text_of(lib).replace("\r\n", "\n").encode("latin1").rstrip(b"\x00\x1a\n ") if lib else None
    add("GENDEF", got is not None and want is not None and got == want.rstrip(b"\x00\x1a\n "),
        "PC360.LIB missing or different from the reference")
    ed = read_file(img, "ED1.TXT")
    add("ED", ed is not None and b"EDIT OK" in ed, "ED1.TXT missing or without the inserted line")
    add("SPOOL", *shows("S08", "Spooler Detaching From Console"))
    add("SSPOOL", *shows("S03", "Spooler"))     # 'Spooler aborted' or 'Spooler not running' (it has finished)
    add("ATTACH", *shows("S04", "Attach Failed"))
    ok1, d1 = shows("S05", absent=("Abort Failed",))
    ok2, d2 = shows("S06", "Abort Failed")
    add("ABORT", ok1 and ok2, (d1 or d2))
    # utilities with no visible effect pass when the suite got on to later steps
    later = has("COPY.TXT") or not has("DELE.TXT")
    add("DSKRESET", later, "suite stopped at or before DSKRESET")
    add("(suite finished)", has("DONE.TXT"), "the last command never ran: some command hung the machine")
    return res


def check_hdboot(img):
    """-> list of (check, ok, detail). The HD image booted and ran DIR and SCR: the screen dump of DIR must list
    the system files, and the file SCR wrote shows that writing to the hard disk works."""
    ok, detail = False, ""
    t = screen(img, "HD1")
    if t is None:
        detail = "no HD1 dump: the system did not get as far as running SCR from the hard disk"
    else:
        low = t.lower()
        miss = [n for n in ("mpm", "dir", "type", "scr") if n not in low]
        ok, detail = not miss, ("missing %s; screen: %s" % (miss, " | ".join(l for l in t.split("\r\n") if l.strip())[-300:]))
    return [("DIR lists the system files", ok, detail), ("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran")]


def check_consoles(img):
    """-> list of (check, ok, detail). Console 0 runs SCR S (15 s, console attached, writes SLEEP.TXT with the
    timer words at start and end); meanwhile console 1 types a file and dumps its screen (c1a); later both
    consoles dump their screens again (c0a, c1b). Every dump starts with 'TICK xxxx' (BIOS timer word)."""
    res = []

    def add(name, ok, detail=""):
        res.append((name, bool(ok), detail))

    def tick(dump):
        t = screen(img, dump)
        m = re.match(r"TICK ([0-9A-F]{4})", t or "")
        return int(m.group(1), 16) if m else None

    c1a, c0a, c1b = screen(img, "c1a"), screen(img, "c0a"), screen(img, "c1b")
    sl = text_of(read_file(img, "SLEEP.TXT")) if read_file(img, "SLEEP.TXT") else None
    m = re.match(r"S ([0-9A-F]{4}) E ([0-9A-F]{4})", sl or "")
    add("console 1 shows TYPE output", c1a is not None and "HELLO FROM MPM-86" in c1a,
        "no c1a dump (console 1 never ran the command)" if c1a is None else "text missing")
    add("console 0 held by SCR S", m is not None, "SLEEP.TXT missing: SCR S did not finish")
    if m and tick("c1a") is not None:
        s0, s1, t = int(m.group(1), 16), int(m.group(2), 16), tick("c1a")
        add("console 1 ran while console 0 was busy", s0 < t < s1, f"timer words: sleep {s0:04X}..{s1:04X}, c1a at {t:04X}")
        add("SCR S really slept", s1 - s0 > 100, f"only {s1 - s0} timer words")
    else:
        add("console 1 ran while console 0 was busy", False, "no timing data")
    add("console 0 screen has its own text", c0a is not None and "SLEPT" in c0a and "HELLO" not in c0a.upper(),
        "no c0a dump" if c0a is None else "SLEPT missing or console 1 text leaked in")
    add("console 1 screen kept its text", c1b is not None and "HELLO FROM MPM-86" in c1b and "SLEPT" not in c1b,
        "no c1b dump" if c1b is None else "HELLO missing or console 0 text leaked in")
    add("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran")
    return res


SUITES = {
    "concurrency": {"image": "mpm86-pc1640-test.img", "marker": "RESULT.TXT", "timeout": 200},
    "consoles": {"image": "mpm86-pc1640-consoles.img", "marker": "DONE.TXT", "timeout": 400},
    "hdboot": {"image": "mpm86-pchd-hdboot.img", "marker": "DONE.TXT", "timeout": 400},
    "utils": {"image": "mpm86-pc1640-utils.img", "marker": "DONE.TXT", "timeout": 900},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="concurrency", choices=list(SUITES))
    ap.add_argument("--image")
    ap.add_argument("--timeout", type=int)
    ap.add_argument("--keep-open", action="store_true")
    ap.add_argument("--hd", action="store_true", help="boot the hard-disk image (build_pc1640.py --hd --test ...), no floppy")
    a = ap.parse_args()
    suite = SUITES[a.suite]
    global TRACK, BLOCK, DIR_OFF, PTR, NDIR
    if a.hd:
        TRACK, BLOCK, DIR_OFF, PTR, NDIR = 8704, 4096, 4 * 8704, 2, 512
    image = a.image or os.path.join(ROOT, "build", "pchd" if a.hd else "pc1640", suite["image"].replace("pc1640", "pchd") if a.hd else suite["image"])
    timeout = a.timeout or suite["timeout"]

    work = os.path.join(ROOT, "build", "test86")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work, exist_ok=True)
    img_path = os.path.join(work, "test.img")
    shutil.copyfile(image, img_path)
    cfg = open(os.path.join(ROOT, "build", "86box", "86box.cfg")).read()
    if a.hd:      # no floppy; the hard disk is on a WD1002A controller
        cfg = re.sub(r"(?m)^fdd_01_fn\s*=.*\n", "", cfg)
        cfg += ("\n[Storage controllers]\nhdc = st506_xt_wd1002a_wx1\n\n[Hard disks]\n"
                "hdd_01_parameters = 17, 4, 615, 0, mfm\nhdd_01_mfm_channel = 0\nhdd_01_fn = " + img_path.replace("\\", "/") + "\n")
    else:
        cfg = re.sub(r"(?m)^fdd_01_fn\s*=.*$", "fdd_01_fn = " + img_path.replace("\\", "/"), cfg)
    open(os.path.join(work, "86box.cfg"), "w").write(cfg)

    proc = subprocess.Popen([find_86box(), "-P", work, "-R", os.path.join(ROOT, "vendor", "86box-roms")])
    t0 = time.time()
    img = b""
    finished = False
    try:
        while time.time() - t0 < timeout:
            time.sleep(5)
            try:
                img = open(img_path, "rb").read()
            except OSError:
                continue
            if dir_entries(img, suite["marker"]) and (a.suite != "concurrency" or read_file(img, suite["marker"])):
                finished = True
                time.sleep(3)           # let the last sectors land
                img = open(img_path, "rb").read()
                break
    finally:
        if not a.keep_open:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()

    elapsed = time.time() - t0
    if a.suite == "concurrency":
        result = read_file(img, "RESULT.TXT") if img else None
        if not result:
            print(f"FAIL: no RESULT.TXT after {timeout} s")
            sys.exit(1)
        text = text_of(result).strip()
        print(f"[{elapsed:.0f} s] {text}")
        sys.exit(0 if text.startswith("PASS") else 1)

    if not img:
        print("FAIL: could not read the disk image")
        sys.exit(1)
    results = (check_consoles(img) if a.suite == "consoles" else check_hdboot(img) if a.suite == "hdboot" else check_utils(img))
    print(f"[{elapsed:.0f} s] {'suite finished' if finished else 'TIMED OUT after %d s' % timeout}")
    for name, ok, detail in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  - {detail}" if not ok and detail else ""))
    sys.exit(0 if all(ok for _, ok, _ in results) else 1)


if __name__ == "__main__":
    main()
