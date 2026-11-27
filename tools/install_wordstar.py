#!/usr/bin/env python3
"""Set up the user's copy of WordStar 3.30 for CP/M-86 for this system.

  python tools/install_wordstar.py [archive.7z]

Needs the Docker image mpm86-cpm86host and WinWorld's "WordStar 3.30 for CPM-86 (files)" archive in
vendor/apps/wordstar/ (the user supplies it; WordStar is proprietary and never part of this repository).
MicroPro's own installer (WINSTALL.CMD) runs under emu2 and is answered with: terminal Heath/Zenith
H89/19 (the XIOS understands its control codes), standard printer, no other change. The result, ready
for `build_pc1640.py --hd --add build/apps/wordstar`, is in build/apps/wordstar. The program files are
listed in its .shared file (read-only + system on the image), so both consoles can run WordStar at once.
"""
import glob, os, shutil, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cpm86, fetch

OUT = os.path.join(ROOT, "build", "apps", "wordstar")
FILES = ("WSU.CMD", "WINSTALL.CMD", "WS.INS", "WSMSGS.OVR", "WSOVLY1.OVR")
# one answer per prompt: any key; continue; product; any key; drive; file to install (default);
# result name; correct; terminal menu; H89/19; correct; leave the menu; save
KEYS = " " "Y" "WS\r" " " "A:\r" "\r" "WS\r" "Y" "A" "L" "Y" "X" "A"


def find(top, name):
    for d, _, files in os.walk(top):
        for f in files:
            if f.upper() == name:
                return os.path.join(d, f)
    return None


def main():
    found = sys.argv[1:] or glob.glob(os.path.join(ROOT, "vendor", "apps", "wordstar", "*.7z"))
    if len(found) != 1:
        sys.exit("expected one WordStar archive in vendor/apps/wordstar/ (or name it on the command line)")
    with tempfile.TemporaryDirectory() as tmp:
        unpacked, work = os.path.join(tmp, "unpacked"), os.path.join(tmp, "work")
        fetch.un7z(found[0], unpacked)
        for n, z in enumerate(glob.glob(os.path.join(glob.escape(unpacked), "**", "*.zip"), recursive=True)):
            fetch.extract_zip(z, os.path.join(unpacked, "zip%d" % n))
        os.makedirs(work)
        for name in FILES:
            src = find(unpacked, name)
            if not src:
                sys.exit("%s is not in the archive" % name)
            shutil.copyfile(src, os.path.join(work, name))
        open(os.path.join(work, "K.TXT"), "wb").write(KEYS.encode("ascii"))
        log = cpm86.run(work, ["timeout 20 emu2 WINSTALL.CMD < K.TXT | head -c 200000 > install.log"])
        text = open(os.path.join(work, "install.log"), "rb").read().decode("latin1") if os.path.exists(os.path.join(work, "install.log")) else log
        ws = find(work, "WS.CMD")
        if "Your new installed WordStar file is" not in text or not ws or b"Heath/Zenith H89/19" not in open(ws, "rb").read():
            sys.exit("the installer did not finish as expected; last output:\n" + text[-1500:])
        shutil.rmtree(OUT, ignore_errors=True)
        os.makedirs(OUT)
        shutil.copyfile(ws, os.path.join(OUT, "WS.CMD"))
        for name in ("WSMSGS.OVR", "WSOVLY1.OVR", "MAILMRGE.OVR"):
            src = find(unpacked, name)
            if src:
                shutil.copyfile(src, os.path.join(OUT, name))
        programs = sorted(os.listdir(OUT))
        with open(os.path.join(OUT, ".shared"), "w", newline="\n") as f:
            f.write("".join(n + "\n" for n in programs))
    print("wrote", OUT, ":", ", ".join(programs), "(shared)")


if __name__ == "__main__":
    main()
