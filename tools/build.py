#!/usr/bin/env python3
"""Build the PC1640 floppy image: boot sector + MPMLDR + MPM.SYS (our XIOS) + a few utilities.

Needs: docker image mpm86-cpm86host, vendor/ fetched, and `python tools/build_stock.py` run
first (rebuilt kernel modules and TMP.RSP in build/stock) and `python tools/build_utils.py`
(rebuilt utilities in build/utils20).
Output: build/pc1640/mpm86-pc1640.img (360K) plus intermediate files.
--hd builds the 20 MB hard-disk image instead (build/pchd/mpm86-pchd.img; A: and B: are the floppy drives,
C: is the hard disk and the system drive).
--no-apps leaves the installed applications out of a hard-disk build (the repository's own checks use it).
Every image carries all the rebuilt utilities, SUBMIT, and for GENSYS and MPMLDR a program that points to
this build (docs/utilities.md). The hard-disk image also gets every installed application
(build/apps/*). --add FOLDER (may be repeated) also puts that folder's files on (user area 0; see
local_files for ".shared").
The default images (no --test, no --image) are yours: building again keeps the files you saved on them and
leaves the old image as *.previous.img. --fresh starts a clean disk. --image FILE writes somewhere else,
without keeping anything.
--freshbuild [FILE] builds a clean disk whose contents are exactly what the image manifest FILE lists, in the user
areas it names (images/<machine>hd-default.json, the machine's own when FILE is left out; docs/image-manifest.md); it keeps nothing from the old disk (that stays
as *.previous.img) and does not add the installed applications by itself.
The system settings GENSYS asks for come from sysgen-hd.ini / sysgen-floppy.ini (created with the shipped values
by the first build of your disk; docs/sysgen.md). --gensys asks for them as GENSYS does, saves them and builds.
--settings FILE uses another file.
--machine NAME builds for another machine (tools/machines.py, docs/machines.md); tools/build_m24.py is the same as
--machine m24: build/m24 and build/m24hd, sysgen-m24-*.ini, images/m24hd-default.json. Test images always have the shipped values unless --settings is given.
An option that is not listed by --help stops the script before it builds.
"""
import argparse, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cpm86, cpmdisk, cpmimage, imagemanifest, machines, mkfloppy, mkhd, sysgen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = os.path.join(ROOT, "vendor")
OUT = os.path.join(ROOT, "build", "pc1640")
STOCK = os.path.join(ROOT, "build", "stock")
# on every image, first and in this order; the other rebuilt utilities follow
# programs that stand in for utilities whose work the build on the PC does: source in shims/ -> command
SHIMS = {"NOGENSYS": "GENSYS", "NOMPMLDR": "MPMLDR"}
RETIRED = ("SSPOOL.CMD",)      # no longer supplied (now STOPSPLR); not carried over from an old image as your file
UTILS = ["DIR", "TYPE", "STAT", "SDIR", "ERA", "PIP", "TOD", "SET", "ABORT", "SHOW", "MPMSTAT"]
APPS = os.path.join(ROOT, "build", "apps")      # one folder for each installed application (tools/install_*.py)


# --test [suite]: the XIOS feeds the suite's text to the console 20 s after the timer starts (see
# AUTOTYPE.LIB). "\r" is Enter, "\x1a" is ^Z, "\x01" a 3 s pause, "\x02" + digit: the text that
# follows is typed on that console, "\x03" + digit: show that console on the screen.
# tools/test86.py --suite <name> checks the result.
def _keys(scans):
    """Autotype text pressing the extended keys with these BIOS scan codes, each written as its ASCII letter
    (H up, P down, K left, M right, G home, O end, I page up, Q page down, R insert, S delete), a 3 s pause
    after each."""
    return "".join("\x05" + c + "\x01" for c in scans)


def _consoles16():
    """All 16 consoles: each types `console` while it is hidden (consoles 7 and up are then in RAM), the screen
    is shown on each of 7..15 in turn (they take the shared page and give it up), and console 0 dumps every
    screen."""
    hexd = "0123456789abcdef"
    t = []
    for k in range(16):
        t += ["\x02" + hexd[k], "user 0\r", "scr c\r", "console\r", "\x01"]
    for k in range(7, 16):
        t += ["\x03" + hexd[k], "\x01"]
        if k in (9, 15):                    # dumped while shown: the page 7 route
            t += ["\x020", "scr d s%s %s\r" % (hexd[k], hexd[k]), "\x01", "\x02" + hexd[k]]
    t += ["\x020", "\x030", "\x01"]
    for k in range(16):
        t += ["scr d z%s %s\r" % (hexd[k], hexd[k]), "\x01"]
    return t + ["scr d done\r"]


SUITES = {
    "concurrency": ["ctest a\r", "ctest b\r", "ctest c\r"],
    "consoles16": _consoles16(),
    # Kermit on COM1 (build with --add, a folder holding KERMITPC.CMD; tools/test86.py plays the other end):
    # console 1 tries to abort it, then it receives UP.BIN and sends it back, then CONNECT passes text both ways
    # (console 1 dumps console 0's screen meanwhile). 1200 baud: 86Box hands the PC received bytes a bit time
    # apart, not a character time, so 1200 there is as hard on the PC as 9600 on a real line.
    "kermit": ["kermitpc\r", "\x021", "user 0\r", "abort kermitpc 0\r", "\x01\x01", "scr d ab 1\r", "\x020",
               "set baud 1200\r", "set file-type binary\r", "receive\r", "send up.bin\r", "connect\r",
               "\x04", "\x01", "to-host\r", "\x01\x01", "\x021", "scr d ct 0\r", "\x01", "\x020",
               "\x1cc", "\x01", "exit\r", "\x01", "scr d done\r"],
    # the same on COM2 with Kermit's timer on; the host goes silent once each way (no CONNECT)
    "kermit2": ["kermitpc\r", "set port com2\r", "set baud 1200\r", "set timer on\r", "set file-type binary\r",
                "show\r", "\x021", "user 0\r", "scr d sh 0\r", "\x01", "\x020",
                "receive\r", "send up.bin\r", "exit\r", "\x01", "scr d done\r"],
    # one block per utility: clear the screen, run it, dump the screen to a file (scr d NAME)
    # hard-disk boot (build with --hd): DIR must list the system files; SCR writes the dump to the disk
    "hdboot": ["scr c\r", "dir\r", "scr d hd1\r", "scr d done\r"],
    # hard-disk drive letters (build with --hd): C: is the hard disk and the prompt starts there; the test floppy
    # is in drive B:; drive A: is empty, and selecting it must leave the system running. The floppy and C:'s
    # BIG.DAT are written by tools/cpmdisk.py (user area 1, a file of two directory entries, one past 512K)
    "hddrives": ["scr c\r", "dir\r", "scr d c1\r", "scr c\r", "dir b:\r", "\x01\x01", "scr d b1\r",
                 "pip c:fromb.txt=b:onfloppy.txt\r", "\x01\x01", "pip b:tob.txt=c:hello.txt\r", "\x01\x01\x01",
                 "pip c:fromu1.txt=b:user1.txt[g1]\r", "\x01\x01", "pip c:twoent.dat=b:twoent.dat[v]\r",
                 "\x01\x01\x01\x01", "pip c:bigcopy.dat=c:big.dat[v]\r", "\x01" * 20,
                 "pip c:=b:wild*.dat\r", "\x01" * 8,
                 "scr c\r", "dir a:\r", "\x01\x01\x01\x01", "scr d a1\r", "scr d done\r"],
    # screen switch only (look at the 86Box window: console 1 is shown from 20 s to about 40 s)
    "switch": ["\x031", "\x01\x01\x01\x01\x01\x01\x01", "\x030"],
    # printer 0, the parallel port (floppy): console 0 prints with PIP; then its LPTEST holds the printer for
    # 15 s while console 1 is refused by PIP and queues a second LPTEST; last, Ctrl-P echo and the spooler
    "parallel": ["pip lst:=hello.txt\r", "\x01\x01",
                 "\x021", "user 0\r", "\x020", "lptest a\r", "\x01",
                 "\x021", "scr c\r", "pip lst:=hello.txt\r", "\x01", "scr d busy\r", "lptest b\r",
                 "\x01" * 14,
                 "\x020", "\x10", "dir hello.txt\r", "\x01", "\x10", "\x01",
                 "spool hello.txt\r", "\x01\x01\x01", "scr d done\r"],
    # neither printer ready (floppy, two printers): console 0's PIP waits for the printer; console 1
    # carries on, then aborts it, and console 0 comes back
    "noprinter": ["pip lst:=hello.txt\r", "\x01\x01",
                  "\x021", "user 0\r", "scr c\r", "dir hello.txt\r", "scr d wait 0\r", "scr d one\r",
                  "abort pip 0\r", "\x01\x01",
                  # the same on COM1 (printer 1)
                  "\x020", "scr c\r", "printer 1\r", "pip lst:=hello.txt\r", "\x01\x01",
                  "\x021", "scr c\r", "dir hello.txt\r", "scr d wait2 0\r", "scr d two\r",
                  "abort pip 0\r", "\x01\x01",
                  "\x020", "scr d done\r"],
    # two printers (floppy): console 0 on COM1 (printer 1). While its LPTEST holds that printer for 15 s,
    # console 1 prints on the parallel port (printer 0), then is refused printer 1 by PIP and queues for it;
    # last, Ctrl-P echo and the spooler on printer 1
    "serial": ["printer 1\r", "pip lst:=hello.txt\r", "\x01\x01",
               "\x021", "user 0\r", "\x020", "lptest a\r", "\x01",
               "\x021", "pip lst:=hello.txt\r", "printer 1\r", "scr c\r", "pip lst:=hello.txt\r", "scr d busy\r",
               "lptest c\r", "\x01" * 16,
               "\x020", "\x10", "dir hello.txt\r", "\x01", "\x10", "\x01",
               "spool hello.txt\r", "\x01\x01\x01", "scr d done\r"],
    # TIMING sends a byte on COM1 every 10 s of MP/M time; tools/test86.py compares the arrivals with the wall clock
    "timing": ["timing\r", "\x01" * 28, "scr d done\r"],
    # MEMTEST asks for memory on a system with "maximum paragraphs per process" set to 3000 (tests/maxmem-test.ini)
    "maxmem": ["scr c\r", "memtest\r", "scr d mem\r", "scr d done\r"],
    # row 25 kept for the status line (tests/statusrow-test.ini, ticket 35): 30 lines scroll, then ESC Y to row 25
    "statusrow": ["type rows.txt\r", "scr d sr\r", "scr d sr1 1\r", "user 5\r",
                  # SCR S holds the console for 15 s, which gives the status line time to follow; the dump then goes
                  # to user area 5 (the test reads it from there)
                  "scr s\r", "scr d sr5\r", "user 0\r", "scr d done\r"],
    # the status line with 10 consoles (tests/statusrow16-test.ini): consoles 7 and up share one screen page and keep
    # the others in RAM. Console 9's line is dumped while it is hidden and again while it is shown
    "statusrow16": ["scr d s0 0\r", "scr d s9 9\r", "\x029", "user 0\r", "scr d s9b 9\r", "\x020", "scr d done\r"],
    # a system generated with other settings (tests/sysgen-test.ini): the eighth console works, then MPMSTAT
    "sysgen": ["\x027", "\x037", "user 0\r", "scr c\r", "dir hello.txt\r", "scr d c7\r", "\x01\x01",
               "scr c\r", "type vtdef.txt\r", "scr d vd\r",
               "\x020", "\x030", "scr c\r", "mpmstat\r", "\x01\x01\x01\x01", "scr d stat\r", "scr d done\r"],
    # console 0 is kept busy by SCR S (15 s, console attached) while console 1 runs commands
    # real key presses (ticket 38, 86Box only): the text only dumps the screen to say the system is up; the host
    # (tests/keys_host.py) then presses the keys of REALKEYS in tools/test86.py in 86Box's window
    "realkeys": ["scr d ready\r"],
    "realkeys16": ["scr d ready\r"],
    # what the BIOS keyboard buffer holds for each real key press (tests/KEYDUMP.A86; keys from tools/test86.py)
    "keydump": ["scr d ready\r"],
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
    "hdfull": ["ctest a\r", "ctest b\r", "ctest c\r", "pip copy.txt=hello.txt\r", "pip bigcopy.dat=mpm.sys\r",
              "scr c\r", "tod\r", "scr d clk\r",     # the date comes from the PC's clock (ticket 32)
              "scr d done\r"],
    # the console's terminal codes: TYPE a file full of them, dump the screen
    "terminal": ["type term.txt\r", "scr d t1\r",
                 # console 0 as a VT100 while console 1 stays an H19
                 "term vt100\r", "scr c\r", "type vt.txt\r", "\x01", "scr d t2\r",
                 "\x021", "user 0\r", "scr c\r", "type term.txt\r", "\x01", "scr d t3\r",
                 # replies and keys (VTTEST starts on an H19): up, left, F1, home, delete; up again
                 "\x020", "term h19\r", "scr c\r", "vttest\r", "\x01", _keys("HK;GS"), "\x01",
                 _keys("H"), "\x01\x01", _keys(";<=>B"), "\x01\x01", "scr d done\r"],
    # WordStar (build with --hd --add build/apps/wordstar, see tools/install_wordstar.py): console 0 edits a file,
    # console 1 dumps console 0's screen meanwhile. \x04: WordStar polls the status before it reads.
    "wordstar": [
        "\x020", "\x04", "ws test.txt\r", "\x01\x01\x01\x01\x01",
        "The quick brown fox.\r", "Second line.", "\x01\x01\x01",
        "\x021", "user 0\r", "scr d wsedit 0\r", "\x01\x01",
        # arrow keys (typed as BIOS extended keys); the digits show where the cursor went
        "\x020", _keys("H"), _keys("KKK"), "1\x01", _keys("MM"), "2\x01",
        _keys("K" * 11), _keys("P"), "3\x01",
        # Home, "4"; End, "5"; Home, Del (removes the 4); Ins (overwrite), Home, "X", Ins
        _keys("G"), "4\x01", _keys("O"), "5\x01", _keys("GS"), _keys("RG"), "X\x01", _keys("R"),
        # 30 more lines, then Page Up, "U", Page Down, "D": the letters show the lines reached
        _keys("O"), "\r" * 30, "last\x01\x01", _keys("I"), "U\x01\x01", _keys("Q"), "D\x01\x01",
        "\x0bd", "\x01\x01\x01\x01", "x", "\x01\x01\x01",
        # these keys at the prompt must do nothing (left would be ^S and hang the console)
        _keys("KMQGS"), "scr d done\r",
    ],
    # WordStar on both consoles at once (build as for "wordstar"). Console 1 stays in user area 1, so it runs
    # the program files from user 0 and saves its own document in user 1.
    "wsshare": [
        "\x020", "\x04", "ws a.txt\r", "\x01\x01\x01\x01\x01",
        "\x021", "ws b.txt\r", "\x01\x01\x01\x01\x01\x01",
        "Beta text.", "\x01\x01\x01",
        "\x020", "Alpha text.", "\x01\x01\x01",
        # console 1 saves, then opens a second new document from the opening menu (D): WordStar resets the
        # disk there, while console 0 has files open on it
        "\x021", "\x0bd", "\x01\x01\x01\x01", "d", "\x01\x01", "c.txt\r", "\x01\x01\x01\x01\x01",
        "Gamma text.", "\x01\x01\x01", "\x0bd", "\x01\x01\x01\x01", "x", "\x01\x01\x01",
        # while console 0 is still editing: a disk reset from here (the same call WordStar makes when it opens a
        # document) must be allowed on the hard disk; then dump both screens
        "user 0\r", "scr c\r", "dskreset c:\r", "\x01\x01", "scr d dr\r", "\x01",
        "scr d ws0 0\r", "\x01\x01",
        "\x020", "\x0bd", "\x01\x01\x01\x01", "x", "\x01\x01\x01",
        "scr d done\r",
    ],
    # dBASE II (build with --hd --add build/apps/dbase, see tools/install_dbase.py): create a database, add two
    # records on the full-screen form, list, index, list again; console 1 dumps console 0's screen
    "dbase": [
        "\x020", "dbase\r", "\x04", "\x01\x01\x01\x01", "\r", "\x01\x01",
        "create people\r", "\x01\x01", "name,c,10\r", "\x01", "age,n,3\r", "\x01", "\r", "\x01\x01", "n", "\x01\x01",
        "use people\r", "\x01\x01", "append\r", "\x01\x01\x01",
        "Zoe\r", "\x01", "30\r", "\x01", "Adam\r", "\x01", "25\r", "\x01\x01", "\r", "\x01\x01",
        "list\r", "\x01\x01", "\x021", "user 0\r", "scr d db1 0\r", "\x01\x01",
        "\x020", "index on name to byname\r", "\x01\x01\x01", "list\r", "\x01\x01",
        "\x021", "scr d db2 0\r", "\x01\x01",
        "\x020", "quit\r", "\x01\x01\x01", "scr d done\r",
    ],
    # Turbo Pascal 3.00B, the patched copy TURBOM (python tools/patch_apps.py tp3; build with --hd --add build/apps/tp3):
    # it runs on console 0 while console 1 lists the disk, which fails with "out of memory" when the program holds every partition
    "turbo": [
        "\x020", "turbom\r", "\x04", "\x01\x01\x01\x01", "n", "\x01\x01\x01\x01",
        "\x021", "user 0\r", "dir\r", "\x01\x01\x01", "scr d tp0 0\r", "\x01\x01", "scr d tp1 1\r", "\x01\x01",
        "scr d done\r",
    ],
    # Zork I through our build of the ZIP interpreter (build with --hd --add build/apps/zork, see docs/zork.md):
    # console 0 plays, console 1 dumps its screen
    "zork": [
        "\x020", "zip zork1.z3\r", "\x04", "\x01\x01\x01\x01", "open mailbox\r", "\x01\x01\x01\x01",
        "\x021", "user 0\r", "scr d zk1 0\r", "\x01\x01",
        "\x020", "read leaflet\r", "\x01\x01\x01\x01", "\x021", "scr d zk2 0\r", "\x01\x01",
        "\x020", "quit\r", "\x01\x01", "y\r", "\x01\x01\x01", "dir\r", "\x01\x01", "\x021", "scr d zk3 0\r", "\x01\x01", "scr d done\r",
    ],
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
        "scr c\r", "stopsplr\r", "scr d s03\r",                        # STOPSPLR (the spooler has finished by now)
        # SUBMIT and ASM86 stop if a key is waiting, hence the long pauses
        "scr c\r", "submit job sub1.txt\r", "\x01" * 10, "scr d s09\r",    # SUBMIT: two commands, one with $1
        "scr c\r", "asm86 hi\r", "\x01" * 10, "scr d s10\r",             # ASM86, then GENCMD and the result
        "pip hicopy.h86=hi.h86[h]\r", "\x01" * 4,                       # PIP checks the hex records it copies
        "gencmd hi 8080\r", "\x01" * 4, "scr c\r", "hi\r", "\x01\x01", "scr d s11\r",
        # DDT86 lists the program; console 1 dumps console 0's screen while DDT86 waits; G0 leaves it
        "scr c\r", "ddt86 hi.cmd\r", "\x01" * 5, "l100,10a\r", "\x01\x01",
        "\x021", "user 0\r", "scr d s12 0\r", "\x01\x01", "\x020", "g0\r", "\x01\x01",
        "scr c\r", "gensys\r", "\x01\x01", "scr d s13\r",                 # the two pointer programs
        "scr c\r", "mpmldr\r", "\x01\x01", "scr d s14\r",
        # TOD: set and show dates around 2000 and 2024 (ticket 16)
        # (TOD waits for a key before it sets the time, then shows it; the space is that key)
        "scr c\r", "tod 12/31/99 12:00:00\r", " ", "\x01", "tod 02/29/00 12:00:00\r", " ", "\x01",
        "tod 02/29/24 12:00:00\r", " ", "\x01", "tod 03/01/24 12:00:00\r", " ", "\x01", "scr d s15\r", "\x01",
        "scr d done\r",
    ],
}


# suites that are built with system settings of their own
SUITE_SETTINGS = {"maxmem": "tests/maxmem-test.ini", "sysgen": "tests/sysgen-test.ini", "consoles16": "tests/consoles16-test.ini", "realkeys16": "tests/consoles16-test.ini", "serial": "tests/two-printers-test.ini",
                  "noprinter": "tests/two-printers-test.ini", "statusrow": "tests/statusrow-test.ini",
                  "statusrow16": "tests/statusrow16-test.ini", "terminal": "tests/terminal-test.ini"}


def _at(row, col):
    return b"\x1bY" + bytes([32 + row, 32 + col])


# what the "terminal" suite types out; tools/test86.py has the screen it must leave
TERM = (b"\x1bE"
        + _at(3, 5) + b"POS35"
        + _at(5, 0) + b"KEEP|ERASED" + _at(5, 5) + b"\x1bK"
        + _at(7, 0) + b"ROW7" + _at(8, 0) + b"ROW8" + _at(9, 0) + b"ROW9" + _at(8, 2) + b"\x1bM"
        + _at(11, 0) + b"ROW11" + _at(12, 0) + b"ROW12" + _at(11, 3) + b"\x1bL"
        + _at(14, 0) + b"ABC" + b"\x1bD\x1bDx"
        + _at(16, 0) + b"DOWN" + b"\x1bBb\x1bA\x1bCc"
        + _at(18, 0) + b"JUNK" + _at(19, 0) + b"MORE" + _at(18, 2) + b"\x1bJ"
        + _at(2, 0) + b"low" + b"\x1bIup"          # reverse line feed
        + _at(19, 0) + b"\x1bpREV\x1bqNORM\x1bx5\x1by5\x1bF\x1b[0;31m.")


def _csi(*parts):
    """text with every "^[" turned into ESC ["""
    return "".join(parts).replace("^[", "\x1b[").encode("latin1")


# what the "terminal" suite types on a VT100 console; tools/test86.py has the screen it must leave. It ends at
# the top, so the prompt that follows overwrites rows 0 and 1 only
VT = _csi("^[2J^[H", "^[4;6HCUP36",
          "^[5;1HKEEP|ERASED^[5;6H^[K",
          "^[6;1HERASE-LEFT|KEEP^[6;11H^[1K",
          "^[7;1HA^[5CB^[2Dc",
          # scroll region rows 8-10: a line feed at its foot, then a reverse one at its head
          "^[8;1HR8^[9;1HR9^[10;1HR10^[11;1HR11^[8;10r^[10;1H\n^[8;1H\x1bM^[r",
          "^[12;1HL12^[13;1HL13^[14;1HL14^[12;14r^[12;1H^[L^[r",
          "^[15;1HABCDEFG^[15;2H^[2P^[15;2H^[3@^[15;7H^[1X",
          # the wrap after column 80 waits for the next character
          "^[16;80HX\rY^[17;80HPQ",
          "^[19;1HS1\x1b7^[20;10Hfar\x1b8S2",
          "^[21;1H\x1b(0lqqk\x1b(Blq\x1b)0\x0ex\x0fx",
          "^[22;1HOK1^[1;31;44mcol^[0m^[?25l^[?25h\x1b=\x1b>^[4h^[2 qOK2",
          "^[23;5Hd\x1bDe\x1bEf", "^[H")
# for the "statusrow" suite: 30 lines, then the cursor is sent to row 25 (ESC Y 8 space), which must stay clear
ROWS = b"".join(b"LINE%02d\r\n" % n for n in range(1, 31)) + b"\x1bY8 BAD"
# for the "sysgen" suite, whose consoles start as VT100s
VTDEF = _csi("^[2J^[10;1HVTDEFAULT^[H")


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
    out.append(("TERM.TXT", pad(TERM)))
    out += [("VT.TXT", pad(VT)), ("VTDEF.TXT", pad(VTDEF)), ("ROWS.TXT", pad(ROWS)),
            ("VTTEST.CMD", open(os.path.join(work, "vttest.cmd"), "rb").read()),
            ("KEYDUMP.CMD", open(os.path.join(work, "keydump.cmd"), "rb").read())]
    out.append(("JOB.SUB", pad(b"pip $1=hello.txt\r\npip sub2.txt=hello.txt\r\n")))
    hi = ["\tcseg", "\torg 100h", "\tmov dx,offset msg", "\tmov cl,9", "\tint 224", "\tmov cl,0", "\tmov dl,0",
          "\tint 224", "msg\tdb 13,10,'ASM86 WORKS',13,10,'$'", "\tdb 0", "\tend"]
    out.append(("HI.A86", pad("".join(l + "\r\n" for l in hi).encode())))
    out.append((defn + ".DEF", pad(open(os.path.join(work, defn + ".DEF"), "rb").read())))
    return out


def local_files(folder, taken):
    """-> (files, shared). files: (NAME.EXT, contents) of every file in FOLDER, to go in user area 0 of the
    image. A file ".shared" in the folder lists names, one a line, that get the read-only and system
    attributes: MP/M then lets several programs have them open at once, from any user area."""
    out = []
    for f in sorted(os.listdir(folder)):
        path = os.path.join(folder, f)
        if not os.path.isfile(path) or f.startswith("."):
            continue
        name = f.upper()
        if not re.fullmatch(r"[A-Z0-9$#@!%&'()\-{}~^_]{1,8}(\.[A-Z0-9$#@!%&'()\-{}~^_]{0,3})?", name):
            sys.exit("--add: %s is not a CP/M file name (8.3)" % f)
        if name in taken:
            sys.exit("--add: %s is already on the image" % name)
        taken.add(name)
        out.append((name, open(path, "rb").read()))
    shared = set()
    listing = os.path.join(folder, ".shared")
    if os.path.exists(listing):
        shared = {l.strip().upper() for l in open(listing) if l.strip()}
        unknown = shared - {n for n, _ in out}
        if unknown:
            sys.exit("--add: .shared names files that are not in the folder: " + ", ".join(sorted(unknown)))
    return out, shared


def options(argv=None):
    """The command line. Anything unrecognised is an error: a mistyped --hd must not build the floppy instead."""
    ap = argparse.ArgumentParser(description="Build a bootable MP/M-86 disk image for the PC1640 (360K floppy).",
                                 allow_abbrev=False)
    ap.add_argument("--hd", action="store_true", help="build the 20 MB hard-disk image instead")
    ap.add_argument("--machine", default=machines.DEFAULT, choices=list(machines.PROFILES),
                    help="the machine to build for (default %s)" % machines.DEFAULT)
    ap.add_argument("--drive-a", choices=machines.FLOPPY_FORMATS, default="360",
                    help="the kind of floppy drive A: is: 360 (default), 720 (3.5 inch), 1200 (5.25 inch high density) or 1440 "
                         "(3.5 inch high density) KB; it also boots a disk of that size, and B: is the same; the machine says which "
                         "it takes (docs/machines.md); built into build/<machine>-a<size>")
    ap.add_argument("--drive-b", choices=machines.FLOPPY_FORMATS, default="360",
                    help="the kind of floppy drive B: is (default 360 KB; as --drive-a; built into build/<machine>-b<size>)")
    ap.add_argument("--add", action="append", default=[], metavar="FOLDER",
                    help="also put this folder's files on the image (may be repeated)")
    ap.add_argument("--image", metavar="FILE", help="write the image to FILE; nothing is kept from an old one")
    ap.add_argument("--no-apps", action="store_true",
                    help="leave out the installed applications (build/apps) from a hard-disk build")
    ap.add_argument("--fresh", action="store_true", help="start a clean disk instead of keeping your files")
    ap.add_argument("--freshbuild", nargs="?", const="", metavar="FILE",
                    help="build a clean disk from the image manifest FILE (docs/image-manifest.md); without FILE, the "
                    "machine's own manifest (images/<machine>hd-default.json)")
    ap.add_argument("--test", nargs="?", const="concurrency", metavar="SUITE",
                    help="build a test image that types the suite's commands itself")
    ap.add_argument("--gensys", action="store_true",
                    help="ask the system generation questions first, and save the answers")
    ap.add_argument("--settings", metavar="FILE", help="the system settings file (default: sysgen-hd.ini or "
                    "sysgen-floppy.ini)")
    a = ap.parse_args(argv)
    if a.gensys and a.test is not None:
        ap.error("--gensys does not go with --test")
    if not all(os.path.isdir(d) for d in a.add):
        ap.error("--add needs an existing folder")
    if a.freshbuild == "":
        a.freshbuild = os.path.join(ROOT, machines.get(a.machine)["manifest"])
    if a.freshbuild:
        if a.test is not None or a.add or a.gensys:
            ap.error("--freshbuild does not go with --test, --add or --gensys (the manifest lists the contents)")
        try:
            manifest = imagemanifest.load(a.freshbuild)
        except imagemanifest.ManifestError as e:
            ap.error(str(e))
        if (manifest["image"] == "hd") != a.hd:
            ap.error("%s is a manifest for the %s image: %s" % (
                a.freshbuild, manifest["image"], "add --hd" if manifest["image"] == "hd" else "leave out --hd"))
        a.fresh = True
    if a.test is not None and a.test not in SUITES:
        ap.error("unknown test suite %r (known: %s)" % (a.test, ", ".join(SUITES)))
    return a


def system_settings(a):
    """-> the system generation settings this build uses (see tools/sysgen.py)."""
    given = a.settings
    if not given and a.test in SUITE_SETTINGS:
        given = os.path.join(ROOT, SUITE_SETTINGS[a.test])
    path = given or machines.settings_path(a.machine, a.hd)
    try:
        if a.test is not None and not given:
            return sysgen.defaults()
        if os.path.exists(path):
            values = sysgen.load(path, a.hd)
        elif given and not a.gensys:
            sys.exit("--settings: there is no file %s" % path)
        else:
            values = sysgen.defaults()
        if a.gensys:
            try:
                values = sysgen.ask(values, a.hd)
            except (EOFError, KeyboardInterrupt):
                sys.exit("\nstopped: nothing was saved or built")
            sysgen.save(path, values, a.hd)
            print("saved", path)
        elif not os.path.exists(path) and not a.image:
            sysgen.save(path, values, a.hd)
            print("created", path, "(the system settings, with the shipped values)")
        errors, warnings = sysgen.validate(values, a.hd)
        if errors:
            sys.exit("system settings: " + "; ".join(errors))
        for w in warnings:
            print("warning:", w)
        print("system settings:", path if os.path.exists(path) else "shipped values")
        return values
    except sysgen.SettingsError as e:
        sys.exit(str(e))


def main():
    global OUT
    a = options()
    hd, add, fresh = a.hd, a.add, a.fresh
    custom = os.path.abspath(a.image) if a.image else None
    test = a.test is not None
    suite = a.test or "concurrency"
    settings = system_settings(a)       # before anything slow: a mistake in them stops here
    nconsoles = int(settings["consoles"], 16)
    machine = a.machine
    if a.drive_a != "360" and (hd or a.drive_a not in machines.get(machine)["drive_a"]):
        sys.exit("--drive-a %s is for the floppy build on a machine whose BIOS takes it: %s takes %s KB (the PC1640's "
                 "drive A: is always 360K)" % (a.drive_a, machine, ", ".join(machines.get(machine)["drive_a"])))
    if a.drive_a != "360" and a.drive_b not in ("360", a.drive_a):
        sys.exit("--drive-a %s makes drive B: the same kind: leave out --drive-b %s" % (a.drive_a, a.drive_b))
    OUT = machines.build_dir(machine, hd, a.drive_b, a.drive_a)
    os.makedirs(OUT, exist_ok=True)
    work = os.path.join(OUT, "work")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    lines = list(SUITES[suite]) if test else []
    if test and suite == "hddrives" and a.drive_b != "360":
        # a bigger disk in B: holds more than a 360K one can: the host put a 400K file on it (cylinders 0 to 44); read it,
        # then write a small file, which lands past it (floppies run in real time, so a long write would take too long)
        at = lines.index("scr c\r", 1 + lines.index("pip c:=b:wild*.dat\r"))
        lines[at:at] = ["pip c:backbig.dat=b:fillbig.dat[v]\r", "\x01" * 40, "pip b:hibig.txt=c:hello.txt\r", "\x01" * 3]
    text = "".join(lines)
    items = [str(ord(c)) if ord(c) < 32 or c == "'" else "'%s'" % c for c in text]
    auto = "autostr\tdb\t" + "".join(x + "," for x in items) + "0\r\n"
    if test and suite.startswith("hdp"):
        # both persistence phases must produce an MPM.SYS of the same size (the host swaps it into the disk
        # between the two boots), so pad the text area to a fixed length
        assert len(items) < 600, "persistence suite text too long"
        auto += "\tdb\t0\r\n" * (600 - len(items))
    open(os.path.join(work, "AUTOTYPE.LIB"), "w", newline="").write(auto)
    statusline = settings["statusline"].strip().upper() == "Y"      # row 25 and the status line RSP (ticket 35)
    store = sysgen.screen_store(nconsoles)      # RAM for the screens of consoles 7 and up (more than 8 consoles)
    open(os.path.join(work, "sysgen.lib"), "w", newline="").write(
        "nconsoles\tequ\t%d\r\nnlists\t\tequ\t%d\r\ntermdef\t\tequ\t%d\r\nrtcyear\t\tequ\t%d\r\nstatline\t\tequ\t%d\r\n"
        "statattr\t\tequ\t0%sh\r\n"
        % (nconsoles, int(settings["printers"], 16), sysgen.TERMINALS.index(sysgen.terminal(settings["terminal"])),
           machines.get(machine)["rtc_year0"], 1 if settings["statusline"].strip().upper() == "Y" else 0,
           sysgen.attribute(settings["statusattr"]))
        + ("bufseg\t\tequ\t0%Xh\r\n" % store[0] if store else ""))
    open(os.path.join(work, "curs.lib"), "w", newline="").write("cur\t\tdw\t%s\r\n" % ",".join(["0"] * nconsoles))
    defn = "PCHD" if hd else "PC360"
    lddefn = "PCHDLD" if hd else defn       # the loader knows only the drive it boots from, as its A:
    for f in sorted({"XIOS.A86", "CONOUT.A86", "CONDATA.A86", "TERM.A86", "LDBIOS.A86", "BOOT.A86", "STATUS.A86", defn + ".DEF", lddefn + ".DEF"}):
        cpm86.crlf(os.path.join(ROOT, "xios", f), os.path.join(work, f))
    # a bigger floppy has its definition made from its format in tools/cpmdisk.py (a 720K one is 80 x 2 x 9: 355 blocks of
    # 2K, 256 directory entries). Drive B: gets its own; with --drive-a drive A: (and, as it is the same disk definition,
    # B:) is of that format, the loader's too
    p = os.path.join(work, defn + ".DEF")
    d = open(p, newline="").read()
    a_def = floppy_def(0, "360")
    if a.drive_a != "360":
        assert d.count(a_def) == 1
        d = d.replace(a_def, floppy_def(0, a.drive_a))
    elif a.drive_b != "360":
        assert d.count("diskdef 1,0") == 1
        d = d.replace("diskdef 1,0", floppy_def(1, a.drive_b))
    open(p, "w", newline="").write(d)
    if a.drive_a != "360" and lddefn != defn:
        p = os.path.join(work, lddefn + ".DEF")
        d = open(p, newline="").read()
        open(p, "w", newline="").write(d.replace(a_def, floppy_def(0, a.drive_a)))
    # per-medium parameters used by XIOS, LDBIOS and the boot sector
    # drive letters in order: BIOS drive number and heads of each (drives.lib: XIOS, ldrives.lib: loader)
    floppies = [(0, 2), (1, 2)]
    harddisk = [(0x80, machines.get(machine)["hd_heads"])]
    for lib, drives in (("drives.lib", floppies + harddisk if hd else floppies),
                        ("ldrives.lib", harddisk if hd else floppies)):
        open(os.path.join(work, lib), "w", newline="").write(
            "ndisks\tdb\t%d\r\nbdrv\tdb\t%s\r\nnhead\tdb\t%s\r\n" % (
                len(drives), ",".join("0%02xh" % d for d, _ in drives), ",".join(str(h) for _, h in drives))
            # dhbit: ORed into the head number of INT 13h. The M24 BIOS double-steps its 3.5" 720K drives (to read 40-track
            # disks) unless bit 7 of the head number is set, so a 720K drive needs it to read an 80-track 720K disk
            + "dhbit\tdb\t%s\r\n" % ",".join("080h" if (d < 2 and machines.get(machine)["bios_720_head_bit"] and
                                                         (a.drive_a == "720" or (d == 1 and a.drive_b == "720")))
                                               else "0" for d, _ in drives))
    # the editing keys whose BIOS scan codes differ from the PC's (the M24's), added to the XIOS's key tables in its copy of
    # xios/CONDATA.A86 (an include cannot be nested): H19 sends the WordStar command, VT100 the ESC sequence
    edk = machines.get(machine).get("edit_keys", {})
    h19 = {"insert": "16h,0", "home": "11h,'S'", "delete": "07h,0", "end": "11h,'D'"}
    vt = {"insert": "2,'2'", "home": "0,'H'", "delete": "2,'3'", "end": "0,'F'"}
    cd = open(os.path.join(work, "CONDATA.A86"), newline="").read()
    for mark, rows in (("@EDKEYH@", h19), ("@EDKEYV@", vt)):
        extra = "".join("\tdb\t%02Xh,%s\t;%s\r\n" % (edk[k], rows[k], k) for k in rows if k in edk)
        cd = re.sub(r";" + mark + r"[^\r\n]*\r?\n", lambda m: extra, cd, count=1)
    open(os.path.join(work, "CONDATA.A86"), "w", newline="").write(cd)
    open(os.path.join(work, "bootcfg.lib"), "w", newline="").write("spt1\tequ\t%d\r\n" % (18 if hd else cpmdisk.FORMATS[a.drive_a].track // 512 + 1))
    cpm86.crlf(os.path.join(ROOT, "tests", "CTEST.A86"), os.path.join(work, "CTEST.A86"))
    cpm86.crlf(os.path.join(ROOT, "tests", "SCR.A86"), os.path.join(work, "SCR.A86"))
    cpm86.crlf(os.path.join(ROOT, "tests", "MEMTEST.A86"), os.path.join(work, "MEMTEST.A86"))
    cpm86.crlf(os.path.join(ROOT, "tests", "TIMING.A86"), os.path.join(work, "TIMING.A86"))
    cpm86.crlf(os.path.join(ROOT, "tests", "LPTEST.A86"), os.path.join(work, "LPTEST.A86"))
    cpm86.crlf(os.path.join(ROOT, "tests", "VTTEST.A86"), os.path.join(work, "VTTEST.A86"))
    cpm86.crlf(os.path.join(ROOT, "tests", "KEYDUMP.A86"), os.path.join(work, "KEYDUMP.A86"))
    for n in SHIMS:
        cpm86.crlf(os.path.join(ROOT, "shims", n + ".A86"), os.path.join(work, n + ".A86"))
    s04 = os.path.join(V, "dri-src", "x", "04")
    for f in ("SYSTEM.LIB", "SYSDAT.LIB"):
        shutil.copyfile(os.path.join(s04, f), os.path.join(work, f.lower()))
    for f in ("LDMPM.H86", "LDBDOS.H86"):
        shutil.copyfile(os.path.join(s04, f), os.path.join(work, f.lower()))
    for t in ("asm86.cmd", "gencmd.cmd", "pip.cmd"):
        shutil.copyfile(os.path.join(V, "cpm86-crossdev", "src", "drtools", t), os.path.join(work, t))
    shutil.copyfile(os.path.join(V, "mpm86-21", "D1", "GENDEF.CMD"), os.path.join(work, "gendef.cmd"))
    steps = [
        "emu2 gendef.cmd %s" % lddefn.lower(),
        "cp %s.lib ldisks.lib" % lddefn.lower(),
        "emu2 gendef.cmd %s" % defn.lower(),
        "cp %s.lib disks.lib" % defn.lower(),
        "emu2 asm86.cmd boot", "emu2 gencmd.cmd boot",
        "emu2 asm86.cmd ldbios",
        "emu2 pip.cmd mpmldr.h86=ldmpm.h86,ldbdos.h86,ldbios.h86",
        "emu2 gencmd.cmd mpmldr 8080 'code[a0400]'",
        "emu2 asm86.cmd xios", "emu2 gencmd.cmd xios 8080",
        "mv xios.cmd xios.mpm",
    ] + ([
        "emu2 asm86.cmd status", "emu2 gencmd.cmd status", "mv status.cmd status.rsp",     # the status line RSP (ticket 35)
    ] if statusline else []) + [
        "emu2 asm86.cmd ctest", "emu2 gencmd.cmd ctest 8080",
        "emu2 asm86.cmd scr", "emu2 gencmd.cmd scr 8080",
        "emu2 asm86.cmd memtest", "emu2 gencmd.cmd memtest 8080",
        "emu2 asm86.cmd timing", "emu2 gencmd.cmd timing 8080",
        "emu2 asm86.cmd lptest", "emu2 gencmd.cmd lptest 8080",
        "emu2 asm86.cmd vttest", "emu2 gencmd.cmd vttest 8080",
        "emu2 asm86.cmd keydump", "emu2 gencmd.cmd keydump 8080",
        "emu2 asm86.cmd term", "emu2 gencmd.cmd term 8080",
    ] + [s for n in SHIMS for s in ("emu2 asm86.cmd %s" % n.lower(), "emu2 gencmd.cmd %s 8080" % n.lower())]
    log = cpm86.run(work, steps)
    open(os.path.join(OUT, "build.log"), "w").write(log)
    errs = [l for l in log.split("\n") if "NUMBER OF ERRORS" in l and "ERRORS:   0." not in l]
    errs += [l for l in log.split("\n") if "ERROR NO" in l]
    if errs:
        print("\n".join(errs)); sys.exit("assembly errors, see build/%s/build.log" % os.path.basename(OUT))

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
    shutil.copyfile(os.path.join(work, "xios.mpm"), os.path.join(mods, "XIOS.MPM"))
    if statusline:
        shutil.copyfile(os.path.join(work, "status.rsp"), os.path.join(mods, "STATUS.RSP"))
    shutil.copyfile(os.path.join(V, "mpm86-21", "D2", "GENSYS.CMD"), os.path.join(mods, "GENSYS.CMD"))
    mpmsys = os.path.join(OUT, "MPM.SYS")
    keys = os.path.join(OUT, "gensys.answers")
    open(keys, "w").write("\n".join(sysgen.answers(settings, hd)) + "\n")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gensys.py"), "--modules", mods,
                        "--answers", keys, "--out", mpmsys], capture_output=True, text=True)
    open(os.path.join(OUT, "gensys.log"), "w").write(r.stdout + r.stderr)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-500:]); sys.exit("GENSYS failed")
    print([l for l in r.stdout.split("\n") if "Operating System" in l])

    if "Trimming" in r.stdout:
        print("note: a memory partition overlapped the operating system and GENSYS shortened it "
              "(build/%s/gensys.log)" % os.path.basename(OUT))
    files = [("MPM.SYS", open(mpmsys, "rb").read())]
    others = sorted(f[:-4].upper() for f in os.listdir(os.path.join(ROOT, "build", "utils20"))
                    if f.lower().endswith(".cmd") and f[:-4].upper() not in UTILS)
    for u in UTILS + others:
        p = os.path.join(ROOT, "build", "utils20", u.lower() + ".cmd")   # rebuilt utilities (tools/build_utils.py)
        if not os.path.exists(p):
            sys.exit("build/utils20/%s.cmd missing: run tools/build_utils.py first" % u.lower())
        files.append((u + ".CMD", open(p, "rb").read()))
    submit = os.path.join(STOCK, "05", "submit.cmd")      # assembly source, built by tools/build_stock.py
    files.append(("SUBMIT.CMD", open(submit, "rb").read()))
    for source, command in SHIMS.items():
        files.append((command + ".CMD", open(os.path.join(work, source.lower() + ".cmd"), "rb").read()))
    files.append(("CTEST.CMD", open(os.path.join(work, "ctest.cmd"), "rb").read()))
    files.append(("SCR.CMD", open(os.path.join(work, "scr.cmd"), "rb").read()))
    files.append(("MEMTEST.CMD", open(os.path.join(work, "memtest.cmd"), "rb").read()))
    files.append(("TIMING.CMD", open(os.path.join(work, "timing.cmd"), "rb").read()))
    files.append(("LPTEST.CMD", open(os.path.join(work, "lptest.cmd"), "rb").read()))
    files.append(("TERM.CMD", open(os.path.join(work, "term.cmd"), "rb").read()))
    # the programs in user area 0 get the system (and read-only) attributes, so that they run from every user area
    system = {n for n, _ in files if n.endswith(".CMD")}
    if test and ((suite in ("utils", "consoles", "terminal", "serial", "noprinter", "parallel", "sysgen", "maxmem", "statusrow", "statusrow16", "realkeys", "keydump") and not hd) or suite.startswith("hdp") or suite in ("hdfull", "wsshare", "hddrives", "statusrow")):
        files += [f for f in utils_suite_files(work, files, defn)
                  # the floppy's 64 directory entries: the terminal fixtures only where they are used
                  if f[0] not in ('VT.TXT', 'VTTEST.CMD', 'KEYDUMP.CMD') or suite in ('terminal', 'realkeys', 'keydump')
                  if f[0] != 'TERM.TXT' or suite != 'utils'
                  if f[0] != 'VTDEF.TXT' or suite == 'sysgen'
                  if f[0] != 'ROWS.TXT' or suite == 'statusrow']
        if suite == 'utils':        # that suite ends with the directory full: DONE.TXT needs the last entry
            # (and the programs only other suites run: the directory held 64 entries, and the TOD dump failed)
            files = [f for f in files if f[0] not in ('LPTEST.CMD', 'MEMTEST.CMD', 'TIMING.CMD', 'TERM.CMD')]
    # the user's disk (the default image): installed applications go on the hard disk without being asked for
    yours = not test and not custom
    if hd and not test and not a.freshbuild and not a.no_apps and os.path.isdir(APPS):
        # (a folder marked ".manifest-only", from tools/export_userareas.py, is for a manifest, not for user 0)
        installed = [os.path.join(APPS, d) for d in sorted(os.listdir(APPS))
                     if os.path.isdir(os.path.join(APPS, d)) and not os.path.exists(os.path.join(APPS, d, ".manifest-only"))]
        add += [d for d in installed if os.path.abspath(d) not in map(os.path.abspath, add)]
    shared = set(system)
    for folder in add:
        added, more = local_files(folder, {n for n, _ in files})
        files += added
        shared |= more
    tag = machines.tag(machine, hd)
    default = os.path.join(OUT, "mpm86-%s.img" % tag)
    suite_img = os.path.join(OUT, "mpm86-%s-%s.img" % (tag, "test" if suite == "concurrency" else suite))
    img = custom or (suite_img if test else default)
    os.makedirs(os.path.dirname(os.path.abspath(img)), exist_ok=True)
    maker = mkhd if hd else mkfloppy.geometry(a.drive_a)
    if a.freshbuild:
        try:
            files = imagemanifest.resolve(imagemanifest.load(a.freshbuild),
                                          [(n, d, n in shared) for n, d in files], ROOT)
        except imagemanifest.ManifestError as e:
            sys.exit(str(e))
        print("--freshbuild %s:" % a.freshbuild)
        print("\n".join("  " + l for l in imagemanifest.summary(files)))
    used = (mkhd if hd else mkfloppy).build(img + ".new", open(os.path.join(work, "boot.cmd"), "rb").read(),
                                            open(os.path.join(work, "mpmldr.cmd"), "rb").read(), files, shared,
                                            *(() if hd else (a.drive_a,)))
    if yours:
        fmt = cpmdisk.FORMATS["hd" if hd else a.drive_a]
        keep_files(img, cpmimage.Layout(maker, fmt.ndir, fmt.ptr), fresh)
    try:
        os.replace(img + ".new", img)
    except PermissionError:
        sys.exit("cannot replace %s: close 86Box (or whatever has the image open) and build again" % img)
    print("wrote", img, "blocks used", used, "of", maker.NBLOCKS)


def floppy_def(n, fmt):
    """The GENDEF line for disk N of floppy format FMT (tools/cpmdisk.py): skew base 1, records per track, block size,
    blocks, directory entries twice (the check size), reserved tracks. For "360" it is the line in xios/PC360.DEF."""
    f = cpmdisk.FORMATS[fmt]
    return "diskdef %d,1,%d,,%d,%d,%d,%d,%d" % (n, f.track // 128, f.block, f.nblocks, f.ndir, f.ndir, f.reserved)


def keep_files(img, layout, fresh):
    """Before IMG is replaced by IMG.new: save a copy of it, and carry the user's files into the new one."""
    if not os.path.exists(img):
        return
    old = open(img, "rb").read()
    shutil.copyfile(img, img[:-4] + ".previous.img")
    if fresh:
        print("--fresh: your files stay only on", img[:-4] + ".previous.img")
        return
    new = bytearray(open(img + ".new", "rb").read())
    try:
        kept = cpmimage.carry_over(old, new, layout, RETIRED)
    except ValueError as e:
        sys.exit("%s was left as it is: %s. Use --fresh to start a clean disk." % (img, e))
    open(img + ".new", "wb").write(new)
    if kept:
        print("kept your files:", ", ".join("%d:%s" % f for f in kept))


if __name__ == "__main__":
    main()
