#!/usr/bin/env python3
"""Unattended concurrency test on the 86Box PC1640.

Builds nothing itself: run `python tools/build_pc1640.py --kernel 21 --test` first. That image's XIOS
types `ctest a`, `ctest b`, `ctest c` at the prompt (AUTOTYPE.LIB), so no keystrokes are injected
and no window focus is needed. CTEST C writes RESULT.TXT (PASS/FAIL plus timings) to the floppy;
this script boots a throwaway copy of the image in 86Box, polls the copy until RESULT.TXT appears
(or the timeout), stops 86Box and exits 0 only on PASS.

Usage: test86.py [--image build/pc1640/mpm86-pc1640-test.img] [--timeout 240] [--keep-open]
"""
import argparse, glob, os, re, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACK, BLOCK, DIR_OFF = 4608, 2048, 2 * 4608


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


def read_file(img, name):
    """Contents of NAME.EXT (user 0) from a CP/M-86 image of this project, or None."""
    want = (name.split(".")[0].ljust(8) + name.split(".")[1].ljust(3)).encode()
    ents = []
    for i in range(64):
        e = img[DIR_OFF + i * 32:DIR_OFF + i * 32 + 32]
        if len(e) == 32 and e[0] == 0 and e[1:12] == want:
            ents.append(e)
    if not ents:
        return None
    ents.sort(key=lambda e: e[12] + 32 * e[14])
    data = b""
    for e in ents:
        recs = e[15] + 128 * (e[12] & 1) if False else e[15]
        ext_blocks = [b for b in e[16:32] if b]
        chunk = b"".join(img[DIR_OFF + b * BLOCK:DIR_OFF + (b + 1) * BLOCK] for b in ext_blocks)
        data += chunk[:recs * 128] if recs < 128 else chunk
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default=os.path.join(ROOT, "build", "pc1640", "mpm86-pc1640-test.img"))
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--keep-open", action="store_true")
    a = ap.parse_args()

    work = os.path.join(ROOT, "build", "test86")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    img_path = os.path.join(work, "test.img")
    shutil.copyfile(a.image, img_path)
    cfg = open(os.path.join(ROOT, "build", "86box", "86box.cfg")).read()
    cfg = re.sub(r"(?m)^fdd_01_fn\s*=.*$", "fdd_01_fn = " + img_path.replace("\\", "/"), cfg)
    open(os.path.join(work, "86box.cfg"), "w").write(cfg)

    proc = subprocess.Popen([find_86box(), "-P", work, "-R", os.path.join(ROOT, "vendor", "86box-roms")])
    t0 = time.time()
    result = None
    try:
        while time.time() - t0 < a.timeout:
            time.sleep(5)
            try:
                result = read_file(open(img_path, "rb").read(), "RESULT.TXT")
            except OSError:
                result = None
            if result:
                break
    finally:
        if not a.keep_open:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
    if not result:
        print(f"FAIL: no RESULT.TXT after {a.timeout} s")
        sys.exit(1)
    text = result.split(b"\x1a")[0].decode("ascii", "replace").strip()
    print(f"[{time.time() - t0:.0f} s] {text}")
    sys.exit(0 if text.startswith("PASS") else 1)


if __name__ == "__main__":
    main()
