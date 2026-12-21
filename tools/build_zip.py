"""Build ZIP.CMD: Infocom's ZIP interpreter (CP/M-86 version D, source supplied by the owner) for MP/M-86.

    python tools/build_zip.py [--src zip.a86] [--game zork1.dat ...] [--assembler asm86|rasm86] [--out DIR]

The source and the game file are not in the repository (docs/zork.md). The tool copies the source, applies the
patches below, assembles it with the era tools under emu2 (ASM86 and GENCMD, or RASM86 and LINK86) and writes
ZIP.CMD and the story files to DIR (default
build/apps/zork; it is emptied first), ready for `build.py --add` or the user-area manifest.
"""
import argparse, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cpm86

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "build", "zip")
DRTOOLS = os.path.join(ROOT, "vendor", "cpm86-crossdev", "src", "drtools")
RASM = os.path.join(ROOT, "build", "apps", "rasm86")        # RASM86.CMD and LINK86.CMD (user area 11 of the manifest)

# the first parameter is in the default FCB at DS:5CH (the loader parses the command line into it); the notes are the
# original's own file name handling, kept: name 8 bytes at 5DH, extension 3 at 65H
CMDLINE = (b"\tMOV\tAX,DS\n\tMOV\tES,AX\n\tCLD\n"
           b"\tCMP\tDS:BYTE PTR .5DH,' '\n\tJNE\tHAVEGM\n"
           b"\tMOV\tCL,9\n\tMOV\tDX,OFFSET USAGE\n\tINT\t224\n\tMOV\tCL,0\n\tINT\t224\t\t;NO GAME NAME: SAY SO AND STOP\n"
           b"HAVEGM:\tMOV\tAL,DS:.5CH\n\tMOV\tGAMFCB,AL\n\tMOV\tSAVFCB,AL\t;DRIVE\n"
           b"\tMOV\tSI,5DH\n\tMOV\tDI,OFFSET GAMFCB+1\n\tMOV\tCX,11\n"
           b"REP\tMOVS\tAL,AL\t\t;NAME AND EXTENSION\n"
           b"\tMOV\tSI,5DH\n\tMOV\tDI,OFFSET SAVFCB+1\n\tMOV\tCX,8\n"
           b"REP\tMOVS\tAL,AL\t\t;SAME NAME FOR THE SAVE FILE (ITS EXTENSION STAYS SAV)\n"
           b"\tCMP\tBYTE PTR GAMFCB+9,' '\n\tJNE\tHAVEEX\n"
           b"\tMOV\tBYTE PTR GAMFCB+9,'D'\n\tMOV\tBYTE PTR GAMFCB+10,'A'\n\tMOV\tBYTE PTR GAMFCB+11,'T'\n"
           b"HAVEEX:\n")
# (what, old text, new text): every one must match exactly once, so a different source version fails loudly
PATCHES = [
    ("RASM86 rejects OFFSET of a number (PADCHR is EQU 5); the value is the same without it",
     b"MOV\tAX,OFFSET PADCHR", b"MOV\tAX,PADCHR"),
    ("the game file comes from the command line (ZIP ZORK1.Z3; no extension means .DAT) instead of the fixed"
     " SEASTALK.DAT; the save file is its name with .SAV",
     b"START:\tMOV\tAX,.15H\n\tMOV\tSS,AX\n\tMOV\tSP,OFFSET STK_TOP\n",
     b"START:\tMOV\tAX,.15H\n\tMOV\tSS,AX\n\tMOV\tSP,OFFSET STK_TOP\n" + CMDLINE),
    ("... and the usage text for no game name",
     b"\t;GTBLKS\nGAMFCB\t", b"USAGE\tDB\t'Usage: ZIP gamefile  (for example ZIP ZORK1.Z3)',13,10,'$'\n\t;GTBLKS\nGAMFCB\t"),
    ("the first read waits for a key to seed the random numbers by polling INT 40 (the original machine's keyboard"
     " status), which does nothing here and loops forever; use BDOS console status",
     b"RNDLP:\tMOV\tDI,4\n\tINT\t40\n\tCMP\tCL,0\n",
     b"RNDLP:\tMOV\tCL,0BH\t\t;MP/M: BDOS console status (the original polled INT 40 here)\n\tINT\t224\n\tCMP\tAL,0\n"),
    ("the terminal strings are ANSI/VT100 (the source's own defaults), so the init string first switches our console to VT100",
     b"STINIT\tDB\t23\t\t;TERMINAL INIT\n\tDB\t27,'[2J'", b"STINIT\tDB\t25\t\t;TERMINAL INIT\n\tDB\t27,'<',27,'[2J'"),
    ("... and the reset string switches it back to H19, the console's usual terminal",
     b"STRESET\tDB\t14\t\t;TERMINAL RESET\n\tDB\t27,'[1;24r',27,'[24;0H'", b"STRESET\tDB\t19\t\t;TERMINAL RESET\n\tDB\t27,'[1;24r',27,'[24;0H',27,'[?2l'"),
    ("MP/M-86 function 53 allocates what MBLEN asks for (FFFFH takes every free partition, so no other console can run"
     " anything): ask for 64K there",
     b"MBLEN\tDW\t0FFFFH", b"MBLEN\tDW\t1000H\t;MP/M: 64K, function 53 allocates it"),
    ("... and drop the second allocation (function 55 would take another 64K block)",
     b"STARTM:\tMOV\tCL,CALMEM\n\tMOV\tDX,OFFSET MBSTT\n\tINT\t224\t\t;ALLOCATE THE BLOCK\n"
     b"\tCMP\tAL,0FFH\n\tJE\tMERR1\t\t;SHOULDN'T EVER HAPPEN\n",
     b"STARTM:\t\t\t\t;MP/M: function 53 has allocated the block already\n"),
]
# MP/M-86 does not keep BP, SI and DI across INT 224 (docs/research/real-software.md); ZIP keeps the Z-machine stack
# pointer in DI and uses SI and BP everywhere, so every system call goes through this routine
WRAPPER = (b"\n\t;MP/M-86 does not keep BP, SI, DI across INT 224 (docs/research/real-software.md); ZIP lives in them\n"
           b"BDOSX:\tPUSH\tBP\n\tPUSH\tSI\n\tPUSH\tDI\n\tPUSH\tES\n\tINT\t224\n\tPOP\tES\n\tPOP\tDI\n\tPOP\tSI\n\tPOP\tBP\n\tRET\n\n")


def patched(path):
    """The source with the patches applied (LF line ends; trailing NULs from the copy dropped)."""
    src = open(path, "rb").read().rstrip(b"\x00\x1a").replace(b"\r\n", b"\n")
    for what, old, new in PATCHES:
        if src.count(old) != 1:
            sys.exit("%s: patch does not apply (%d matches): %s" % (path, src.count(old), what))
        src = src.replace(old, new)
    src, calls = re.subn(rb"INT\t224", b"CALL\tBDOSX", src)
    # BDOSX itself must make the real call: its INT 224 is the only one left
    if src.count(b"\nMERR1:\t") != 1:
        sys.exit("%s: no MERR1 label to put the system call routine before" % path)
    return src.replace(b"\nMERR1:\t", WRAPPER + b"MERR1:\t"), calls


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default=os.path.join(RASM, "zip.a86"))
    ap.add_argument("--game", action="append", help="a story file to copy to the output (repeatable; default zork1.dat)")
    ap.add_argument("--assembler", choices=("asm86", "rasm86"), default="asm86")
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "apps", "zork"))
    a = ap.parse_args(argv)
    games = a.game or [os.path.join(RASM, "zork1.dat")]
    for f in [a.src] + games:
        if not os.path.isfile(f):
            sys.exit("%s not found (the ZIP source and the story files are the owner's, see docs/zork.md)" % f)
    for f in games:
        if not re.fullmatch(r"[A-Za-z0-9]{1,8}(\.[A-Za-z0-9]{1,3})?", os.path.basename(f)):
            sys.exit("%s: the output name must be an 8.3 file name" % f)
    src, calls = patched(a.src)
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    open(os.path.join(WORK, "ZIP.A86"), "wb").write(src.replace(b"\n", b"\r\n"))
    if a.assembler == "asm86":
        for t in ("asm86.cmd", "gencmd.cmd"):
            shutil.copyfile(os.path.join(DRTOOLS, t), os.path.join(WORK, t))
        steps = ["emu2 asm86.cmd zip", "emu2 gencmd.cmd zip"]
    else:
        for t in ("RASM86.CMD", "LINK86.CMD"):
            shutil.copyfile(os.path.join(RASM, t), os.path.join(WORK, t))
        steps = ["emu2 RASM86.CMD zip", "emu2 LINK86.CMD zip"]
    log = cpm86.run(WORK, steps)
    open(os.path.join(WORK, "build.log"), "w").write(log)
    made = {f.lower(): f for f in os.listdir(WORK)}
    if not re.search(r"NUMBER OF ERRORS:\s+0\.", log) or "zip.cmd" not in made:
        print(log)
        sys.exit("assembly failed, see build/zip/build.log and the listing in build/zip")
    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(a.out)
    shutil.copyfile(os.path.join(WORK, made["zip.cmd"]), os.path.join(a.out, "ZIP.CMD"))
    for f in games:
        shutil.copyfile(f, os.path.join(a.out, os.path.basename(f).upper()))
    print("%d system calls rerouted; wrote ZIP.CMD (%d bytes) and %s to %s"
          % (calls, os.path.getsize(os.path.join(a.out, "ZIP.CMD")), ", ".join(os.path.basename(f).upper() for f in games), a.out))


if __name__ == "__main__":
    main()
