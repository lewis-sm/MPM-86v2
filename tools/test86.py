#!/usr/bin/env python3
"""Unattended tests on the 86Box PC1640 and M24 (and the M24 under PCE, --emulator pce; the PC1640 and, for information, the M24 under MAME, --emulator mame).

Build a test image first (`python tools/build.py --test [suite]`). The XIOS of that
image types the suite's commands itself (AUTOTYPE.LIB), so no keystrokes are injected and no window
focus is needed. Programs leave their results as files on the floppy; this script boots a throwaway
copy of the image in 86Box, polls the copy until the suite's end marker file appears (or the
timeout), stops 86Box, and judges the files.

  concurrency (default)  CTEST A/B/C: two processes at once; verdict in RESULT.TXT, exit 0 only on PASS
  utils                  every rebuilt utility is run; one PASS/FAIL line each, exit 0 only if all pass
  consoles               two consoles: console 1 works while console 0 is held; screens stay apart
  terminal               the console's VT52 / H19 control codes leave the expected screen
  wordstar (--hd)        WordStar edits and saves a file (needs tools/install_wordstar.py)
  wsshare (--hd)         WordStar on both consoles at once (needs the same)
  zork (--hd)            Zork I runs under our build of the ZIP interpreter (needs build/apps/zork, docs/zork.md)
  hddrives (--hd)        drive letters: floppies A: and B:, hard disk C:
  dbase (--hd)           dBASE II creates, lists and indexes a database (needs tools/install_dbase.py)

Usage: test86.py [--suite NAME] [--hd] [--machine pc1640|m24|at286] [--emulator 86box|pce|mame]
  --emulator mame  the PC1640 under MAME (set MPM_MAME; docs/research/mame.md); the serial, parallel, kermit2 and realkeys suites cannot run there [--drive-a SIZE] [--drive-b SIZE]
                 [--date YYYY-MM-DD] [--build] [--image PATH] [--timeout S] [--keep-open] [--run]
  --emulator pce   the M24 under PCE (docs/research/pce-m24.md); the kermit suites cannot run there
  --date           start the M24's clock chip at noon on that date, 86Box and --suite hdfull only (ticket 32)
  --drive-a/-b SIZE drive A: or B: is a floppy drive of SIZE KB (360, 720, 1200 or 1440) with a disk of that size: which
                   machines take which is in docs/machines.md
  --build          build the image for the suite first (tools/build.py)
  --run            no suite: start the machine on the machine's real image (floppy, or hard disk with --hd; --image
                   names another) for you to use, and wait until you close the emulator. The image is attached itself,
                   not a copy, so what you do on the disk stays. Build it first (build.py [--hd] [--freshbuild FILE])
The suite list above is not complete: SUITES, further down, is.
"""
import argparse, threading, datetime, glob, os, re, shutil, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cpmdisk, machines

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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


def find_mame():
    """MAME (ticket 24): MPM_MAME, then mame on the PATH, then vendor/mame. Its ROM sets are the owner's."""
    if os.environ.get("MPM_MAME"):
        return os.environ["MPM_MAME"]
    for p in (shutil.which("mame"), os.path.join(ROOT, "vendor", "mame", "mame.exe")):
        if p and os.path.exists(p):
            return p
    sys.exit("mame.exe not found: set MPM_MAME (ticket 24)")


def find_pce():
    if os.environ.get("MPM_PCE"):
        return os.environ["MPM_PCE"]
    p = os.path.join(ROOT, "vendor", "pce-0.2.2-xt-m24", "bin", "pce-ibmpc.exe")
    if os.path.exists(p):
        return p
    sys.exit("pce-ibmpc.exe not found: put PCE in vendor/pce-0.2.2-xt-m24 or set MPM_PCE (ticket 36)")


def write_pce_config(vmdir, image, hd, floppy_b=None, printer=True):
    """Write VMDIR/pce.cfg for PCE configured as an Olivetti M24 (docs/research/pce-m24.md): the part of
    tests/pce-m24.cfg before its disk block, then IMAGE as drive A: (a floppy, 40 or 80 x 2 x 9) or, with HD, as the
    hard disk (615 x 4 x 17) with drive A: empty. FLOPPY_B is a second floppy. What reaches the parallel port (printer 0)
    is written to VMDIR/parallel.txt, what reaches COM1 to VMDIR/serial.txt, as the 86Box configuration does.
    Without PRINTER the parallel port is left out (no printer) and COM1 has no device."""
    os.makedirs(vmdir, exist_ok=True)
    path = lambda p: os.path.abspath(p).replace("\\", "/")
    spec = lambda p: path(p).replace(":", "::")     # in a character driver's options a colon is doubled (U::/...)
    text = open(os.path.join(ROOT, "tests", "pce-m24.cfg"), encoding="utf-8").read().replace("\r\n", "\n").split("# our floppy")[0]
    text = re.sub(r"\tboot = \d+", "\tboot = %d" % (128 if hd else 0), text, count=1)
    for old, new in (("ser1.out", "serial.txt"), ("ser2.out", "serial2.txt"),
                     ("par1.out", "parallel.txt"), ("par2.out", "parallel2.txt")):
        text = text.replace("build/pce/" + old, spec(os.path.join(vmdir, new)))
    if not printer:
        text = re.sub(r"parport \{\n\taddress = 0x378\n.*?\n\}\n", "", text, count=1, flags=re.S)
        text = text.replace('driver = "stdio:file=%s:flush=1"' % spec(os.path.join(vmdir, "serial.txt")), 'driver = "null"')

    if "720" in (SETUP.drive_a, SETUP.drive_b):     # the M24's one switch for 720K drives
        text = text.replace("switches1 = 0x60", "switches1 = 0x61")

    def disk(drive, file, c, h, s):
        return ('disk {\n\tdrive    = %s\n\ttype     = "image"\n\tfile     = "%s"\n\tc        = %d\n\th        = %d\n'
                '\ts        = %d\n\toptional = 1\n}\n\n' % (drive, path(file), c, h, s))
    text += disk("0x80", image, 615, 4, 17) if hd else disk("0x00", image, 80 if SETUP.drive_a == "720" else 40, 2, 9)
    if floppy_b:
        text += disk("0x01", floppy_b, 80 if SETUP.drive_b == "720" else 40, 2, 9)
    open(os.path.join(vmdir, "pce.cfg"), "w", encoding="utf-8", newline="\n").write(text)


# ------------------------------------------------------------ the emulated machine

CONFIG = """[General]
confirm_exit = 0
vid_renderer = qt_software

[Machine]
cpu_family = 8086
cpu_multi = 1
cpu_speed = {speed}
cpu_use_dynarec = 0
machine = {machine}
mem_size = 640

[Video]
gfxcard = internal

[Floppy and CD-ROM drives]
fdd_01_check_bpb = 0
{floppy}fdd_02_type = none

[Input devices]
keyboard_type = keyboard_pc_xt
mouse_type = none

[Ports (COM & LPT)]
serial1_enabled = 1
serial1_device = file
lpt1_device = file

[File (COM) #1]
path = {serial}
append = 0

[File (LPT) #1]
path = {parallel}
strobe = 1
append = 0
"""
HD_CONFIG = """
[Storage controllers]
hdc = {hdc}

[Hard disks]
hdd_01_parameters = 17, 4, 615, 0, {bus}
hdd_01_{bus}_channel = {channel}
hdd_01_fn = {image}
"""


# the machine (tools/machines.py): 86Box machine name, CPU clock in Hz, hard-disk controller (internal: its own)
HD_BUS = {False: {'bus': 'mfm', 'channel': '0'}, True: {'bus': 'ide', 'channel': '0:0'}}   # the drive's bus follows the controller
MACHINES = {n: (p["box86"]["machine"], p["box86"]["speed"], p["box86"]["hdc"]) for n, p in machines.PROFILES.items()}


class Setup:
    """What the command line chose, read by the configuration writers and the checks. main() fills in the one
    instance, SETUP, before anything runs; the defaults are the PC1640's with 360K floppies."""
    machine = machines.DEFAULT
    drive_a = "360"     # --drive-a: drive A: boots a disk of this size, in KB (builds with --drive-a); machines.FLOPPY_FORMATS
    drive_b = "360"     # --drive-b: the floppy in drive B: of the hddrives suite is of this size
    date = None         # --date: the date the M24's clock chip starts with (a datetime.date), not the host's
    fdd = None          # --fdd: 86Box type of drive A: (525_2dd 360K, 525_2hd 1.2 MB, 35_2dd 720K, 35_2hd 1.44 MB)
    build = os.path.join(ROOT, "build", "pc1640")   # the build folder of the image under test
    volume = cpmdisk.FORMATS["360"]     # the layout of the disk the checks read: --hd or --drive-a choose another (tools/cpmdisk.py)


SETUP = Setup()


def mm58174_regs(d):
    """The 16 registers of the M24's MM58174 for noon on D: one BCD digit each (units, then tens), as 86Box keeps
    them. The chip has no year: the M24 BIOS counts years from a leap year in register 15 (docs/research/year-2000.md)."""
    r = [0] * 16
    r[6], r[7] = 12 % 10, 12 // 10              # hours (minutes and seconds stay 0)
    r[8], r[9] = d.day % 10, d.day // 10
    r[10] = (d.weekday() + 1) % 7 + 1           # 1 = Sunday
    r[11], r[12] = d.month % 10, d.month // 10
    r[15] = d.year % 8
    r[13] = 8 >> (r[15] & 3)                    # leap-year status as 86Box sets it: 8, 4, 2, 1 by the year's low two bits
    return bytes(r)


def at_cmos(a_type, b_type, hd_type, ram_kb, video=0x20, ext_kb=None):
    """The 128 bytes of an AT's CMOS RAM that the BIOS wants before it will boot: floppy types (0x10, 1 = 360K,
    2 = 1.2 MB, 3 = 720K, 4 = 1.44 MB), hard disk type (0x12, 2 = 615 x 4 x 17), equipment (0x14), base and extended
    memory (0x15 to 0x18, 0x30), and the checksum of 0x10 to 0x2D (0x2E). The clock registers are left for the BIOS."""
    c = bytearray(128)
    c[0x0A], c[0x0B], c[0x0D] = 0x26, 0x02, 0x80
    c[0x10] = a_type << 4 | b_type
    c[0x12] = hd_type << 4
    c[0x14] = 0x01 | (0x40 if b_type else 0) | video      # floppies present; video: 0x20 colour 80 x 25 (CGA), 0 for an EGA or VGA card
    ext = max(ram_kb - 640, 0) if ext_kb is None else ext_kb      # the 286's BIOS counts from 640K, the 386's from 1M
    c[0x15], c[0x16] = 640 & 255, 640 >> 8
    c[0x17], c[0x18] = ext & 255, ext >> 8
    c[0x30], c[0x31] = c[0x17], c[0x18]
    s = sum(c[0x10:0x2E])
    c[0x2E], c[0x2F] = s >> 8, s & 255
    return bytes(c)


FDD_CMOS = {"525_2dd": 1, "525_2hd": 2, "35_2dd": 3, "35_2hd": 4}     # 86Box drive type -> CMOS floppy type


def write_config(vmdir, image, hd, floppy_b=None, printer=True, pipe=False):
    """Write VMDIR/86box.cfg: a PC1640 that boots IMAGE from drive A:, or (HD) from the hard disk with drive A:
    empty. FLOPPY_B puts that image in a second 360K drive. What reaches the parallel port (printer 0) is
    written to VMDIR/parallel.txt, what reaches COM1 to VMDIR/serial.txt; without PRINTER the parallel port
    reports no paper (a file device without a file) and nothing is connected to COM1."""
    os.makedirs(vmdir, exist_ok=True)
    image = os.path.abspath(image).replace("\\", "/")
    floppy = "" if hd else f"fdd_01_fn = {image}\n"
    serial = os.path.abspath(os.path.join(vmdir, "serial.txt")).replace("\\", "/")
    parallel = serial[:-len("serial.txt")] + "parallel.txt" if printer else ""
    machine, speed, hdc = MACHINES[SETUP.machine]
    text = (CONFIG.format(floppy=floppy, serial=serial, parallel=parallel, machine=machine, speed=speed)
            + (HD_CONFIG.format(image=image, hdc=hdc, **HD_BUS[hdc.startswith('ide')]) if hd else ""))
    if not printer:
        text = text.replace("serial1_device = file\n", "serial1_device = none\n")
    if pipe:                                    # COM1 or COM2 (PIPE) is a Windows named pipe that 86Box serves
        if pipe == 1:
            text = text.replace("serial1_device = file\n", "serial1_device = pipe\n")
        else:
            text = text.replace("serial1_enabled = 1\n", "serial1_enabled = 1\nserial2_enabled = 1\nserial2_device = pipe\n")
        text += "\n[Named Pipe (COM) #%d]\npath = mpm86-com%d\nmode = 1\n" % (pipe, pipe)
    if not SETUP.fdd and (SETUP.drive_a != "360" or (SETUP.drive_b == "720" and machines.get(SETUP.machine)["bios_720_head_bit"])):
        text = text.replace("fdd_01_check_bpb = 0\n", "fdd_01_check_bpb = 0\nfdd_01_type = %s\n" % machines.DRIVE_TYPES[SETUP.drive_a if SETUP.drive_a != "360" else "720"])   # (an M24's one switch: both drives 720K)
    if SETUP.fdd:
        text = text.replace("fdd_01_check_bpb = 0\n", "fdd_01_check_bpb = 0\nfdd_01_type = %s\n" % SETUP.fdd)
    if floppy_b:
        floppy_b = os.path.abspath(floppy_b).replace("\\", "/")
        text = text.replace("fdd_02_type = none\n", "fdd_02_type = %s\nfdd_02_fn = %s\n" % (machines.DRIVE_TYPES[SETUP.drive_b], floppy_b))
    box = machines.get(SETUP.machine)["box86"]  # what an AT-class machine needs besides the PC's settings
    if box.get("cpu"):                          # the CPU family (the PC's settings say 8086); the speed is in the profile
        text = text.replace("cpu_family = 8086", "cpu_family = %s" % box["cpu"])
    if box.get("gfx"):
        text = text.replace("gfxcard = internal", "gfxcard = %s" % box["gfx"])
    if box.get("keyboard"):
        text = text.replace("keyboard_type = keyboard_pc_xt", "keyboard_type = %s" % box["keyboard"])
    if box.get("ram"):
        text = text.replace("mem_size = 640", "mem_size = %d" % box["ram"])
    if box.get("cmos"):                         # without a valid CMOS the BIOS stops at its setup screen
        a_type = FDD_CMOS[SETUP.fdd or machines.DRIVE_TYPES[SETUP.drive_a]]
        b_type = FDD_CMOS[machines.DRIVE_TYPES[SETUP.drive_b]] if floppy_b else 0
        os.makedirs(os.path.join(vmdir, "nvr"), exist_ok=True)
        open(os.path.join(vmdir, "nvr", box["machine"] + ".nvr"), "wb").write(
            at_cmos(a_type, b_type, 2 if hd else 0, box["ram"], box["cmos_video"], box.get("cmos_ext")))
    if SETUP.date:                              # the chip keeps its time from VMDIR/nvr/m24.nvr, not the host's
        text = text.replace("[Machine]\n", "[Machine]\ntime_sync = disabled\n", 1)
        os.makedirs(os.path.join(vmdir, "nvr"), exist_ok=True)
        open(os.path.join(vmdir, "nvr", "m24.nvr"), "wb").write(mm58174_regs(SETUP.date))
    open(os.path.join(vmdir, "86box.cfg"), "w").write(text)


# ------------------------------------------------------------ the emulators
# One class for each emulator the suites can run on. main() and run_vm() ask these objects and do not test the
# emulator's name: a new emulator (MAME, ticket 24) is another class here, listed in EMULATORS.

def _hosts():
    """The host side of a serial line: tests/kermit_host.py and tests/timing_host.py."""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import kermit_host, timing_host
    return kermit_host, timing_host


class Emulator:
    name = ""               # the --emulator value
    machines = None         # the --machine values it runs (the first is its default); None: every machine
    fdd = True              # it takes --fdd
    clock = True            # --date can set its clock
    no_suites = {}          # suite name -> why it cannot run here

    def validate(self, a):
        """Exit with a message if the options in A (the parsed arguments) ask for what this emulator cannot do."""
        if self.machines:
            if a.machine == machines.DEFAULT:
                a.machine = self.machines[0]
            if a.machine not in self.machines:
                sys.exit("--emulator %s runs only %s: use --machine %s" % (self.name, ", ".join(self.machines), self.machines[0]))
        if not self.fdd and (a.drive_a in ("1200", "1440") or a.drive_b in ("1200", "1440")):
            sys.exit("--emulator %s: only 360K and 720K floppies" % self.name)
        if a.fdd and not self.fdd:
            sys.exit("--fdd is an 86Box drive type: not for --emulator %s" % self.name)
        if a.suite in self.no_suites:
            sys.exit("--emulator %s: %s" % (self.name, self.no_suites[a.suite]))
        if a.date:
            if not self.clock or a.machine != "m24":
                sys.exit("--date: only for --machine m24 on an emulator whose clock can be set (86box)")
            if a.suite != "hdfull":
                sys.exit("--date: only --suite hdfull checks the date")

    def launch(self, work, image, hd, floppy_b, printer, line):
        """Write the configuration into WORK and start the emulator on IMAGE. LINE is the COM port (1 or 2) with a
        program of ours at the other end, or False. -> the subprocess."""
        raise NotImplementedError

    def sync(self, img_path):
        """Bring the plain disk image at IMG_PATH up to date with the emulator's own copy, if it keeps one."""

    def serial_host(self, name, suite, work, line):
        """The host side of LINE for suite NAME: -> (function, extra arguments), called as function(stop, result, *extra)."""
        raise NotImplementedError


class Box86(Emulator):
    name = "86box"

    def launch(self, work, image, hd, floppy_b, printer, line):
        write_config(work, image, hd, floppy_b, printer, line)
        return subprocess.Popen([find_86box(), "-P", work, "-R", os.path.join(ROOT, "vendor", "86box-roms"),
                                 "--noconfirm"])      # lets taskkill close it

    def serial_host(self, name, suite, work, line):    # a Windows named pipe
        kermit_host, timing_host = _hosts()
        if suite.get("host") == "timing_host":
            return timing_host.run, (line,)
        return kermit_host.run, (line, name == "kermit2")


class Pce(Emulator):
    name = "pce"            # PCE configured as an Olivetti M24 (ticket 36, docs/research/pce-m24.md)
    machines = ("m24",)
    fdd = False
    clock = False           # PCE has no way to set its clock
    no_suites = dict.fromkeys(("kermit", "kermit2"), "PCE's serial line here only writes to a file (stdio driver); "
                              "Kermit needs both ways")
    no_suites.update(dict.fromkeys(("realkeys", "realkeys16", "keydump"), "the keys are sent to 86Box's window (tests/keys_host.py)"))

    def launch(self, work, image, hd, floppy_b, printer, line):
        write_pce_config(work, image, hd, floppy_b, printer)
        return subprocess.Popen([find_pce(), "-c", os.path.join(work, "pce.cfg"), "-l", os.path.join(work, "pce.log"),
                                 "-g", "olivetti", "-r"], cwd=ROOT)

    def serial_host(self, name, suite, work, line):    # no pipe: time the capture file as it grows
        return _hosts()[1].watch, (os.path.join(work, "serial.txt"),)


class Mame(Emulator):
    name = "mame"          # MAME's own pc1640 driver, the stock ROMs (ticket 24, docs/research/mame.md)
    machines = ("pc1640", "m24")      # the m24 driver is marked preliminary by MAME: its results are for information only
    fdd = False             # the driver has two 360K 5.25\" drives
    clock = False
    interactive = False     # --run: a window at the real speed; the suites run with no video, as fast as it can
    seconds = None          # the suite's timeout: a hard disk run stops itself after that much emulated time (see launch)
    suite = None            # the suite being run (set by run_vm)
    no_suites = dict.fromkeys(("realkeys", "realkeys16", "keydump"), "the keys are sent to 86Box's window (tests/keys_host.py)")
    no_suites["kermit2"] = "the PC1640 driver has one serial port (COM1); kermit2 needs COM2"
    no_suites["parallel"] = ("MAME's PC1640 reports its printer busy all the time (it does not invert the busy line: "
                            "src/mame/amstrad/pc1512.cpp), so PIP LST: waits for ever; docs/research/mame.md")
    no_suites["serial"] = ("half of it prints on the parallel port, which cannot work on MAME (see parallel); the serial "
                           "printer itself does print: docs/research/mame.md")

    def launch(self, work, image, hd, floppy_b, printer, line):
        mame = find_mame()
        cmd = [mame, SETUP.machine, "-rompath", os.path.join(os.path.dirname(mame), "roms"),
               "-cfg_directory", os.path.join(work, "cfg"), "-nvram_directory", os.path.join(work, "nvram"),
               "-skip_gameinfo", "-window", "-nonvram_save"]
        if not self.interactive:
            cmd += ["-video", "none", "-sound", "none"]
            if self.suite != "timing":      # the timing suite times the bytes with the host's clock: real speed
                cmd += ["-nothrottle"]
        if self.suite in ("serial", "timing", "kermit") or line:
            if SETUP.machine != "pc1640":
                sys.exit("--emulator mame: serial only on the pc1640")
            # the serial port is a null modem that connects to us over TCP; what arrives is also written to serial.txt
            kermit_host, _ = _hosts()
            kermit_host.SOCKET = kermit_host.SocketLine(os.path.join(work, "serial.txt"))
            cmd += ["-rs232", "null_modem", "-bitb", "socket.127.0.0.1:%d" % kermit_host.SOCKET.port]
            # the null modem has a baud rate of its own: the Kermit and timing programs run at 1200 (tests/mame_clock.lua)
            os.environ["MPM_MAME_BAUD"] = "1200" if self.suite in ("kermit", "timing") else "9600"
        if SETUP.machine == "pc1640":
            # a blank NVRAM leaves the clock chip at 1 January 1980: tests/mame_clock.lua sets the host's date and time
            cmd += ["-autoboot_script", os.path.join(ROOT, "tests", "mame_clock.lua")]
        if SETUP.machine == "m24":
            if hd:
                sys.exit("--emulator mame --machine m24: no hard disk set up yet (ticket 24)")
            # the M24 BIOS asks "Select Alternate CPU (y/n)?" (the Z8000 board) and waits: tests/mame_m24.lua answers n
            cmd += ["-autoboot_script", os.path.join(ROOT, "tests", "mame_m24.lua")]
        if hd:
            # MAME takes a hard disk as a CHD, and a plain .hd file gets a geometry of its own that our loader does not
            # find MPM.SYS in: so the image goes into an uncompressed CHD with the machine's geometry. MAME writes into
            # it as it runs; sync() reads it back out into the plain image.
            heads = machines.PROFILES[SETUP.machine]["hd_heads"]
            cyls = os.path.getsize(image) // (heads * 17 * 512)
            self.chd = os.path.join(work, "test.chd")
            subprocess.run([os.path.join(os.path.dirname(mame), "chdman.exe"), "createhd", "-f", "-i", image, "-o", self.chd,
                            "-c", "none", "--chs", "%d,%d,17" % (cyls, heads), "-ss", "512"], check=True, capture_output=True)
            cmd += ["-isa1", "hdc", "-hard1", self.chd]
        else:
            cmd += ["-flop1", image]
        # MAME runs for the suite's timeout in emulated time (6 to 7 times faster than the clock) and exits itself. A
        # hard disk run cannot be watched for the end marker: chdman cannot read the CHD while MAME has it open
        if self.seconds and not self.interactive:
            cmd += ["-seconds_to_run", str(self.seconds)]
        if printer and SETUP.machine == "pc1640":     # a printer on the parallel port writes what it is sent to parallel.txt (as 86Box's does)
            open(os.path.join(work, "parallel.txt"), "wb").close()        # MAME opens it, so it must exist
            cmd += ["-centronics", "printer", "-prin", os.path.join(work, "parallel.txt")]
        if floppy_b:
            cmd += ["-ic112:1", "525dd", "-flop2", floppy_b]      # the second drive is an option of the driver
        return subprocess.Popen(cmd, cwd=work)

    def serial_host(self, name, suite, work, line):    # a TCP connection (kermit_host.SOCKET), not a named pipe
        kermit_host, timing_host = _hosts()
        if suite.get("host") == "timing_host":
            return timing_host.run, (line,)
        return kermit_host.run, (line, name == "kermit2")

    def sync(self, img_path):
        if getattr(self, "chd", None) and os.path.exists(self.chd):
            subprocess.run([os.path.join(os.path.dirname(find_mame()), "chdman.exe"), "extracthd", "-f", "-i", self.chd,
                            "-o", img_path], capture_output=True)


EMULATORS = {e.name: e() for e in (Box86, Pce, Mame)}


# ------------------------------------------------------------ reading the CP/M image

def dir_entries(img, name, user=0):
    """Directory entries (32-byte) of NAME.EXT in user area USER, sorted by extent."""
    base, _, ext = name.upper().partition(".")
    want = base.ljust(8).encode() + ext.ljust(3).encode()
    ents = []
    v = SETUP.volume
    for i in range(v.ndir):
        e = img[v.dir_off + i * 32:v.dir_off + i * 32 + 32]
        # compare without the attribute bits (bit 7 of the name/type characters)
        if len(e) == 32 and e[0] == user and bytes(c & 0x7F for c in e[1:12]) == want:
            ents.append(e)
    ents.sort(key=lambda e: e[12] + 32 * e[14])
    return ents


def read_file(img, name, user=0):
    """Contents of NAME.EXT, or None if the file is not on the disk."""
    ents = dir_entries(img, name, user)
    if not ents:
        return None
    data, v = b"", SETUP.volume
    for e in ents:
        recs = e[15] + 128 * (e[12] & v.exm)      # with an exm of 1 an entry holds two logical extents
        chunk = b"".join(img[v.dir_off + b * v.block:v.dir_off + (b + 1) * v.block] for b in entry_blocks(e))
        data += chunk[:recs * 128]
    return data


def entry_blocks(e):
    return [b for b in (e[16:32] if SETUP.volume.ptr == 1 else [e[16 + k] | e[17 + k] << 8 for k in range(0, 16, 2)]) if b]


def check_alloc(img):
    """Problems in the directory/allocation of the image (empty list = consistent): block numbers out of range
    or inside the directory, a block used twice, an extent that holds fewer blocks than its record count."""
    probs, seen = [], {}
    v = SETUP.volume
    first = v.ndir * 32 // v.block
    for i in range(v.ndir):
        e = img[v.dir_off + i * 32:v.dir_off + i * 32 + 32]
        if e[0] >= 16:
            continue                              # unused (E5) or a label/stamp entry
        nm = bytes(c & 0x7F for c in e[1:12]).decode("latin1")
        bl = entry_blocks(e)
        for b in bl:
            if b < first or b >= v.nblocks:
                probs.append("%s: block %d out of range" % (nm, b))
            elif b in seen:
                probs.append("%s: block %d also used by %s" % (nm, b, seen[b]))
            seen[b] = nm
        total = e[15] + 128 * (e[12] & v.exm)
        if -(-total * 128 // v.block) > len(bl):
            probs.append("%s: %d records but only %d blocks" % (nm, total, len(bl)))
    return probs


def swap_file(dst, src, name):
    """Copy the data blocks of NAME from image SRC into image DST (same directory shape required)."""
    de, se = dir_entries(dst, name), dir_entries(src, name)
    if len(de) != len(se) or any(len(entry_blocks(a)) != len(entry_blocks(b)) or a[15] != b[15] for a, b in zip(de, se)):
        raise ValueError("%s has a different size in the two images" % name)
    dst, v = bytearray(dst), SETUP.volume
    for a, b in zip(de, se):
        for x, y in zip(entry_blocks(a), entry_blocks(b)):
            dst[v.dir_off + x * v.block:v.dir_off + (x + 1) * v.block] = src[v.dir_off + y * v.block:v.dir_off + (y + 1) * v.block]
    return bytes(dst)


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
    ref = os.path.join(SETUP.build, "work", "pc360.lib")           # the reference the build under test made
    lib = read_file(img, "PC360.LIB")
    want = open(ref, "rb").read().replace(b"\r\n", b"\n") if os.path.exists(ref) else None
    got = text_of(lib).replace("\r\n", "\n").encode("latin1").rstrip(b"\x00\x1a\n ") if lib else None
    add("GENDEF", got is not None and want is not None and got == want.rstrip(b"\x00\x1a\n "),
        "PC360.LIB missing or different from the reference")
    ed = read_file(img, "ED1.TXT")
    add("ED", ed is not None and b"EDIT OK" in ed, "ED1.TXT missing or without the inserted line")
    add("SPOOL", *shows("S08", "Spooler Detaching From Console"))
    add("STOPSPLR", *shows("S03", "Spooler"))   # 'Spooler aborted' or 'Spooler not running' (it has finished)
    ran = [n for n in ("SUB1.TXT", "SUB2.TXT") if text_of(read_file(img, n) or b"") == text_of(hello or b"?")]
    add("SUBMIT", len(ran) == 2, "files made by the submitted commands: %s of SUB1.TXT, SUB2.TXT" % (ran or "none"))
    add("ASM86", has("HI.H86") and shows("S10", "NUMBER OF ERRORS:   0")[0], shows("S10", "NUMBER OF ERRORS:   0")[1])
    records = lambda n: [l for l in text_of(read_file(img, n) or b"").split() if l.startswith(":")]
    add("PIP [H]", records("HI.H86") and records("HICOPY.H86") == records("HI.H86"),
        "HICOPY.H86 has %d of %d hex records" % (len(records("HICOPY.H86")), len(records("HI.H86"))))
    add("GENCMD and run", *shows("S11", "ASM86 WORKS"))
    add("DDT86", *shows("S12", "DDT86", "MOV", "INT"))
    add("GENSYS (pointer)", *shows("S13", "GENSYS does not run", "build.py"))
    add("MPMLDR (pointer)", *shows("S14", "MPMLDR is not run", "build.py"))
    add("TOD (dates after 1999)", *shows("S15", "Fri 12/31/99 12:00", "Tue 02/29/00 12:00",
                                         "Thu 02/29/24 12:00", "Fri 03/01/24 12:00"))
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
    MPM.SYS (the programs have the system attribute, which DIR does not list: docs/divergences.md), and the file
    SCR wrote shows that writing to the hard disk works."""
    ok, detail = False, ""
    t = screen(img, "HD1")
    if t is None:
        detail = "no HD1 dump: the system did not get as far as running SCR from the hard disk"
    else:
        low = t.lower()
        miss = [n for n in ("mpm",) if n not in low]
        ok, detail = not miss, ("missing %s; screen: %s" % (miss, " | ".join(l for l in t.split("\r\n") if l.strip())[-300:]))
    return [("DIR lists MPM.SYS", ok, detail), ("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran")]


def check_hdpersist(img1, img2):
    """-> list of (check, ok, detail). img1: disk after the first boot (pip, era, ren done by the guest, read back
    by the host); img2: disk after the reboot, where the guest listed what it found and erased one more file."""
    res = []

    def add(name, ok, detail=""):
        res.append((name, bool(ok), detail))

    def has(img, n):
        return bool(dir_entries(img, n))

    hello1, mpm1 = read_file(img1, "HELLO.TXT"), read_file(img1, "MPM.SYS")
    add("boot 1: PIP copy of a small file", hello1 is not None and read_file(img1, "COPY.TXT") == hello1, "COPY.TXT missing or different")
    add("boot 1: PIP copy of MPM.SYS (several extents)", mpm1 is not None and read_file(img1, "BIGCOPY.DAT") == mpm1,
        "BIGCOPY.DAT missing or different from MPM.SYS")
    add("boot 1: ERA removed DELE.TXT", not has(img1, "DELE.TXT") and has(img1, "DELE2.TXT"), "DELE.TXT still there or DELE2.TXT lost")
    new1 = read_file(img1, "NEW1.TXT")
    add("boot 1: REN gave NEW1.TXT", new1 is not None and b"RENAME ME" in new1 and not has(img1, "OLD1.TXT"), "NEW1.TXT missing or OLD1.TXT still there")
    p = check_alloc(img1)
    add("boot 1: directory and allocation consistent", not p, "; ".join(p[:3]))

    def rows(name):
        t = screen(img2, name)
        return None if t is None else t.upper()

    a, b, c = rows("p2a"), rows("p2b"), rows("p2c")
    add("after reboot: DIR sees the copy and the rename", a is not None and re.search(r"COPY\s+TXT", a) and re.search(r"NEW1\s+TXT", a)
        and not re.search(r"OLD1\s+TXT", a) and not re.search(r"DELE\s+TXT", a), "no p2a dump" if a is None else "screen: " + " | ".join(l for l in a.split("\r\n") if l.strip())[-250:])
    add("after reboot: DIR sees BIGCOPY.DAT", b is not None and re.search(r"BIGCOPY\s+DAT", b), "no p2b dump" if b is None else "missing")
    add("after reboot: TYPE reads the renamed file", c is not None and "RENAME ME" in c, "no p2c dump" if c is None else "text missing")
    add("after reboot: BIGCOPY.DAT intact", read_file(img2, "BIGCOPY.DAT") == mpm1, "differs from MPM.SYS")
    add("after reboot: ERA of COPY.TXT works", not has(img2, "COPY.TXT") and has(img2, "HELLO.TXT"), "COPY.TXT still there or HELLO.TXT lost")
    p = check_alloc(img2)
    add("after reboot: directory and allocation consistent", not p, "; ".join(p[:3]))
    add("(suite finished)", has(img2, "DONE2.TXT"), "the last command never ran")
    return res


def check_hdfull(img):
    """-> list of (check, ok, detail): CTEST's verdict, and the files the guest wrote to the hard disk."""
    res = []
    r = read_file(img, "RESULT.TXT")
    t = text_of(r).strip() if r else None
    res.append(("two concurrent processes (CTEST)", bool(t and t.startswith("PASS")), t or "no RESULT.TXT"))
    hello, mpm = read_file(img, "HELLO.TXT"), read_file(img, "MPM.SYS")
    res.append(("PIP copy of a small file", hello is not None and read_file(img, "COPY.TXT") == hello, "COPY.TXT missing or different"))
    res.append(("PIP copy of MPM.SYS", mpm is not None and read_file(img, "BIGCOPY.DAT") == mpm, "BIGCOPY.DAT missing or different"))
    p = check_alloc(img)
    res.append(("directory and allocation consistent", not p, "; ".join(p[:3])))
    # TOD shows the host's date (86Box gives the PC its clock from the host's), allowing for midnight
    shown = screen(img, "CLK")
    days = [SETUP.date] if SETUP.date else [datetime.date.today() + datetime.timedelta(d) for d in (-1, 0, 1)]
    want = ["%s %02d/%02d/%02d" % (d.strftime("%a"), d.month, d.day, d.year % 100) for d in days]
    res.append(("TOD shows the PC's date", shown is not None and any(w in shown for w in want),
                "wanted one of %s; screen: %s" % (want, " | ".join(
                    l.strip() for l in (shown or "no dump").splitlines() if l.strip())[:300])))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


# row -> text the "terminal" suite's TERM.TXT must leave on the screen (build.py TERM)
TERM_ROWS = {3: "     POS35", 5: "KEEP|", 7: "ROW7", 8: "ROW9", 9: "", 11: "", 12: "ROW11", 13: "ROW12",
             14: "AxC", 16: "DOWN  c", 17: "    b", 18: "JU", 19: "REVNORM.", 1: "   up", 2: "low"}
# the same for VT.TXT on a VT100 console (VT); characters above 7Fh are the PC's line drawing
VT_ROWS = {3: "     CUP36", 4: "KEEP|", 5: "           KEEP", 6: "A    cB", 7: "", 8: "R9", 9: "R10", 10: "R11",
           11: "", 12: "L12", 13: "L13", 14: "A   DE G", 15: "Y" + " " * 78 + "X", 16: " " * 79 + "P", 17: "Q",
           18: "S1S2", 19: "         far", 20: "\xda\xc4\xc4\xbflq\xb3x", 21: "OK1colOK2", 22: "    d",
           23: "     e", 24: "f"}
# what VTTEST collects: H19 identify; cursor position and attributes replies; up, left, F1, home, delete; up in
# application mode; the attributes of bold, reverse, red on blue, blink, reversed green, normal; H19 identify
VT_KEYS = (b"\x1b/K" + b"\x1b[5;10R" + b"\x1b[?1;0c" + b"\x1b[A\x1b[D\x1bOP\x1b[H\x1b[3~" + b"\x1bOA"
           + bytes([0x0F, 0x70, 0x14, 0x87, 0x20, 0x07]) + b"\x1b/K"
           + b"\x1bP\x1bQ\x1bR\x1bS\x1bW")      # then, on the H19 console: F1, F2, F3, F4 and F8


def check_terminal(img):
    res = []
    for dump, label, rows_wanted, skip in (("t1", "H19", TERM_ROWS, ()), ("t2", "VT100", VT_ROWS, ()),
                                           ("t3", "H19 on console 1", TERM_ROWS, (1, 2))):
        d = read_file(img, dump + ".TXT")
        if d is None:
            res.append(("screen dump of the %s codes" % label, False, "no %s dump" % dump))
            continue
        text = d.split(b"\x1a")[0].decode("latin1")
        rows = [l.rstrip() for l in text.split("\r\n")][1:]     # the dump starts with its TICK line
        bad = ["row %d: expected %r, got %r" % (n, want, rows[n] if n < len(rows) else None)
               for n, want in sorted(rows_wanted.items())
               if n not in skip and (n >= len(rows) or rows[n] != want)]
        res.append(("%s codes leave the expected screen" % label, not bad, "; ".join(bad)))
    got = read_file(img, "VTKEYS.DAT")
    res.append(("replies, keys and attributes", got is not None and got.startswith(VT_KEYS),
                "no VTKEYS.DAT" if got is None else "expected %r, got %r" % (VT_KEYS, got[:len(VT_KEYS)])))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


def check_wordstar(img):
    """-> list of (check, ok, detail): the screen while WordStar edits, and the file it saved."""
    t = screen(img, "wsedit")
    shown = "" if t is None else " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-600:]
    res = [("editing screen shows the typed text", t is not None and "The quick brown fox." in t and "Second line." in t,
            "no wsedit dump" if t is None else "screen: " + shown),
           ("editing screen shows the status line", t is not None and "TEST.TXT" in t.split("\r\n")[1],
            "screen: " + shown)]
    f = read_file(img, "TEST.TXT")
    body = text_of(f) if f is not None else None
    # from column 12 (0-based) of line 2: up, 3 left, "1"; 2 right, "2"; 11 left, down, "3"
    want = "The quick1 b2rown fox.\r\nXe3cond line.5\r\n"
    res.append(("saved file shows arrows, Home, End, Del and Insert worked", body is not None and body.startswith(want),
                "no TEST.TXT" if body is None else "expected %r, got %r" % (want, body.split("\x1a")[0][:120])))
    # 30 new lines and "last" follow (lines 2..31, 0-based).  Page Up from the end puts "U" on line 20,
    # Page Down returns to the last line, where "D" lands inside "last"
    lines = body.split("\x1a")[0].split("\r\n") if body else []
    shown = {n: l for n, l in enumerate(lines) if n > 1 and l}
    res.append(("Page Up moved back up the file", shown.get(20) == "U", "lines with text: %s" % shown))
    res.append(("Page Down moved forward again", shown.get(31) == "lDast" and len(lines) == 32, "lines with text: %s" % shown))
    res.append(("(back at the prompt)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


FLOPPY_TEXT = b"READ FROM THE FLOPPY\r\n"
USER1_TEXT = b"FROM USER AREA ONE\r\n"
# no two records alike, so a block or extent in the wrong place shows
TWOENT = b"".join(b"%-126d\r\n" % i for i in range(320))      # 40K: two directory entries on a floppy
BIG = b"".join(b"%-126d\r\n" % i for i in range(4800))        # 600K: extent numbers past 31
FILLBIG = BIG[:400 * 1024]                                     # fills the first 400K of a disk bigger than 360K
MID = b"".join(b"%-126d\r\n" % i for i in range(208))         # 26K: one entry that goes past 16K


def check_hddrives(img):
    """-> list of (check, ok, detail): A: and B: are the floppy drives, C: the hard disk (test floppy in B:)."""
    res = []

    def shows(label, dump, *needles):
        t = screen(img, dump)
        low = "" if t is None else t.lower()
        miss = [n for n in needles if n.lower() not in low]
        res.append((label, t is not None and not miss, "no %s dump" % dump if t is None else
                    "missing %s; screen: %s" % (miss, " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-300:])))

    shows("prompt and DIR are on C:, the hard disk", "c1", "0C>", "mpm", "dir")
    shows("DIR B: lists the floppy", "b1", "onfloppy")
    got = read_file(img, "FROMB.TXT")
    res.append(("PIP read a file from B:", got is not None and got.startswith(FLOPPY_TEXT), "no or wrong FROMB.TXT on C:"))
    f = os.path.join(ROOT, "build", "test86", "floppyb.img")
    b = open(f, "rb").read() if os.path.exists(f) else b""
    for label, name, want in (("PIP read user area 1 of the floppy", "FROMU1.TXT", USER1_TEXT),
                              ("MP/M read a two-entry file written by cpmdisk", "TWOENT.DAT", TWOENT),
                              ("MP/M read and rewrote a 600K file written by cpmdisk", "BIGCOPY.DAT", BIG)):
        got = read_file(img, name)
        res.append((label, got is not None and got.startswith(want),
                    "no %s on C:" % name if got is None else "%s differs (%d bytes)" % (name, len(got))))
    for name, want in (("WILDMID.DAT", MID), ("WILDBIG.DAT", TWOENT)):    # docs/divergences.md, D1
        got = read_file(img, name)
        res.append(("PIP wildcard copy is whole: %s, %dK" % (name, len(want) // 1024), got == want,
                    "not on C:" if got is None else "%d bytes instead of %d" % (len(got), len(want))))
    res.append(("(directory consistent)", not check_alloc(img), "; ".join(check_alloc(img)[:3])))
    res.append(("PIP wrote a file to B:", b"HELLO FROM MPM-86" in b and b"TOB     TXT" in b, "TOB.TXT not on the floppy"))
    if SETUP.drive_b != "360":        # more than a 360K disk holds: a 400K file the host wrote is read, and a file MP/M writes after it
        got = read_file(img, "BACKBIG.DAT")
        res.append(("MP/M read a 400K file from the %sK disk in B:" % SETUP.drive_b, got is not None and got.startswith(FILLBIG),
                    "no BACKBIG.DAT on C:" if got is None else "BACKBIG.DAT differs (%d bytes)" % len(got)))
        vol = cpmdisk.Volume(bytearray(b), cpmdisk.FORMATS[SETUP.drive_b]) if b else None
        hi = vol.read("HIBIG.TXT") if vol else None
        res.append(("MP/M wrote a file to B: past the first 400K, the host reads it", hi is not None and hi.startswith(b"HELLO FROM MPM-86"),
                    "HIBIG.TXT missing or different on the floppy image"))
    shows("empty drive A: is reported, system still running", "a1", "dir a:", "0C>")
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


def check_dbase(img):
    """-> list of (check, ok, detail): dBASE II creates, fills, lists and indexes a database."""
    res = []

    def rows(name):
        t = screen(img, name)
        return None if t is None else [l.rstrip() for l in t.split("\r\n") if l.strip()]

    for label, name, order in (("LIST shows the records as entered", "db1", ("Zoe", "Adam")),
                               ("LIST after INDEX shows them by name", "db2", ("Adam", "Zoe"))):
        r = rows(name)
        at = [None, None] if r is None else [max([i for i, l in enumerate(r) if who in l], default=None) for who in order]
        res.append((label, None not in at and at[0] < at[1],
                    "no %s dump" % name if r is None else "screen: " + " | ".join(r)[-400:]))
    dbf = read_file(img, "PEOPLE.DBF")
    res.append(("database file holds both records", dbf is not None and b"Zoe" in dbf and b"Adam" in dbf,
                "no PEOPLE.DBF" if dbf is None else "records missing"))
    res.append(("index file written", read_file(img, "BYNAME.NDX") is not None, "no BYNAME.NDX"))
    res.append(("(back at the prompt)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


def check_turbo(img):
    """-> list of (check, ok, detail): Turbo Pascal (TURBOM) runs on console 0 and leaves memory for a DIR on console 1."""
    rows = lambda t: " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-400:]
    t0, t1 = screen(img, "tp0"), screen(img, "tp1")
    return [("Turbo Pascal is running on console 0", t0 is not None and "BORLAND" in t0 and "Logged drive" in t0, "no tp0 dump" if t0 is None else "screen: " + rows(t0)),
            ("DIR on console 1 has memory to run", t1 is not None and "DIR" in t1.upper() and "memory" not in t1.lower(),
             "no tp1 dump" if t1 is None else "screen: " + rows(t1)),
            ("(back at the prompt)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran")]


def check_zork(img):
    """-> list of (check, ok, detail): Zork I starts and answers two commands (screens dumped from console 1)."""
    res = []
    for label, name, want in (("OPEN MAILBOX is answered", "zk1", "reveals a leaflet"),
                              ("READ LEAFLET is answered", "zk2", "WELCOME TO ZORK")):
        t = screen(img, name)
        shown = "" if t is None else " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-500:]
        res.append((label, t is not None and want in t and "Fatal error" not in t,
                    "no %s dump" % name if t is None else "screen: " + shown))
    t = screen(img, "zk1")
    rows = [] if t is None else t.split("\r\n")[1:]        # the dump starts with its TICK line
    res.append(("status line on the top row, the story below it",
                bool(rows) and "West of House" in rows[0] and "Score:" in rows[0] and "Moves:" in rows[0]
                and not any("Score:" in r for r in rows[1:]),
                "no zk1 dump" if t is None else "top row: %r" % rows[0].rstrip()))
    t = screen(img, "zk3")
    res.append(("QUIT leaves a working prompt (DIR lists the game)", t is not None and "ZORK1" in t and "ZIP" in t and "Fatal error" not in t,
                "no zk3 dump" if t is None else "screen: " + " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-300:]))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


def check_wsshare(img):
    """-> list of (check, ok, detail): two copies of WordStar at once, one per console."""
    t = screen(img, "ws0")
    shown = "" if t is None else " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-600:]
    res = [("console 0 still editing after console 1 finished", t is not None and "C:A.TXT" in t and "Alpha text." in t
            and "Beta" not in t, "no ws0 dump" if t is None else "screen: " + shown)]
    for who, name, user, want in (("console 0", "A.TXT", 0, "Alpha text."), ("console 1", "B.TXT", 1, "Beta text."),
                                  ("console 1 second document", "C.TXT", 1, "Gamma text.")):
        f = read_file(img, name, user)
        body = None if f is None else text_of(f)
        res.append(("%s saved its own file (user %d)" % (who, user), body is not None and body.startswith(want) and
                    body.strip() == want, "no %s" % name if body is None else repr(body[:80])))
    d = screen(img, "dr")
    res.append(("hard disk can be reset while the other console has files open",
                d is not None and "dskreset" in d.lower() and "denied" not in d.lower(),
                "no dr dump" if d is None else "screen: " + " | ".join(l.rstrip() for l in d.split("\r\n") if l.strip())[-250:]))
    res.append(("(back at the prompt)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


def check_parallel(img, printed, serial):
    """-> list of (check, ok, detail): what two consoles printed on printer 0, the parallel port (PRINTED).
    The system has one printer, so nothing may reach COM1 (SERIAL)."""
    res = []
    hello = b"HELLO FROM MPM-86\r\nSECOND LINE\r\n"
    line = lambda c, n: ("LPTEST %s line %02d %s\r\n" % (c, n, c * 26)).encode()
    block = {c: b"".join(line(c, n) for n in range(1, 41)) for c in "AB"}
    pos = {c: printed.find(block[c]) for c in "AB"}
    tail = repr(printed[-200:])
    res.append(("PIP LST: printed the file", printed.startswith(hello), repr(printed[:80])))
    res.append(("console 0's 40 lines arrived unbroken", pos["A"] >= 0, tail))
    res.append(("console 1's 40 lines arrived unbroken", pos["B"] >= 0, tail))
    res.append(("console 1 waited: its lines come after console 0's",
                0 <= pos["A"] and pos["B"] >= pos["A"] + len(block["A"]), str(pos)))
    t = screen(img, "busy") or ""
    res.append(("PIP on console 1 was told the printer is busy", "busy" in t.lower(),
                " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-200:]))
    after = printed[pos["B"] + len(block["B"]):] if pos["B"] >= 0 else b""
    res.append(("Ctrl-P copied the console to the printer", b"HELLO    TXT" in after.upper(), repr(after[:160])))
    res.append(("the spooler printed the file", hello in after, repr(after[-120:])))
    res.append(("nothing else of the refused PIP was printed", printed.count(hello) == 2, str(printed.count(hello))))
    res.append(("nothing reached COM1", serial == b"", repr(serial[:200])))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


def check_noprinter(img):
    """-> list of (check, ok, detail): printing to a port that is not ready waits, and can be aborted."""
    res = []

    def shows(label, dump, want, unwanted=None):
        t = screen(img, dump)
        low = "" if t is None else t.lower()
        good = t is not None and want.lower() in low and not (unwanted and unwanted.lower() in low)
        res.append((label, good, "no %s dump" % dump if t is None else
                    "screen: " + " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-300:]))

    shows("console 0 is still waiting in PIP", "wait", "pip lst:=hello.txt", "abort")
    shows("console 1 runs commands meanwhile", "one", "HELLO    TXT")
    res.append(("(suite finished) ABORT freed console 0", bool(dir_entries(img, "DONE.TXT")),
                "console 0 never read another command"))
    t = screen(img, "wait2") or ""
    # (not the status line, row 25, which the system generates by default)
    last = ([l for l in t.split("\r\n") if l.strip() and not l.startswith("MP/M-86  Console")] or [""])[-1]
    res.append(("serial not ready: console 0 is still waiting in PIP", "PIP" in last.upper(), "last line: " + last))
    shows("serial not ready: console 1 runs commands meanwhile", "two", "HELLO    TXT")
    return res


def check_serial(img, serial, parallel):
    """-> list of (check, ok, detail): two printers; what reached COM1 (SERIAL, printer 1) and the parallel
    port (PARALLEL, printer 0)."""
    res = []
    hello = b"HELLO FROM MPM-86\r\nSECOND LINE\r\n"
    line = lambda c, n: ("LPTEST %s line %02d %s\r\n" % (c, n, c * 26)).encode()
    block = {c: b"".join(line(c, n) for n in range(1, 41)) for c in "AC"}
    pos = {c: serial.find(block[c]) for c in "AC"}
    tail = repr(serial[-200:])
    res.append(("PIP LST: printed the file on printer 1", serial.startswith(hello), repr(serial[:80])))
    res.append(("console 0's 40 lines arrived unbroken", pos["A"] >= 0, tail))
    res.append(("console 1's 40 lines arrived unbroken", pos["C"] >= 0, tail))
    res.append(("console 1 waited for printer 1", 0 <= pos["A"] and pos["C"] >= pos["A"] + len(block["A"]),
                str(pos)))
    # PIP on printer 0 ran before the refusal below, so printer 1 was held while it printed
    res.append(("printer 0 printed while printer 1 was held, and got nothing else", parallel == hello,
                repr(parallel[:200])))
    t = screen(img, "busy") or ""
    res.append(("PIP for printer 1 on console 1 was told it is busy", "busy" in t.lower(),
                " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-200:]))
    after = serial[pos["C"] + len(block["C"]):] if pos["C"] >= 0 else b""
    res.append(("Ctrl-P copied the console to printer 1", b"HELLO    TXT" in after.upper(), repr(after[:160])))
    res.append(("the spooler printed the file on printer 1", hello in after, repr(after[-120:])))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


def check_maxmem(img):
    """-> list of (check, ok, detail): "maximum paragraphs per process" is 3000 (tests/maxmem-test.ini) and the one
    memory partition is 7000 paragraphs. MEMTEST reports the largest block it is given and whether 4000h can be had.
    MP/M-86 2.0 does not enforce the setting (docs/sysgen.md), so these checks state that; if the kernel ever does,
    they fail and should be turned round."""
    t = screen(img, "mem") or ""
    shown = "screen: " + " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-200:]
    m = re.search(r"MAXMEM ([0-9A-F]{4})", t)
    got = int(m.group(1), 16) if m else None
    return [("the setting is not enforced: a process is given more than 3000 paragraphs", got is not None and got > 0x3000, shown),
            ("the setting is not enforced: 4000h paragraphs can be had", "ALLOC4000 OK" in t, shown),
            ("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran")]


def check_statusrow(img):
    """-> list of (check, ok, detail): with the status line on, programs have 24 rows and row 25 stays blank."""
    d = screen(img, "sr")
    rows = [] if d is None else [l.rstrip() for l in d.split("\r\n")][1:]
    d1 = screen(img, "sr1")
    rows1 = [] if d1 is None else [l.rstrip() for l in d1.split("\r\n")][1:]
    shown = "no sr dump" if d is None else "rows: %r" % rows[-8:]
    # ROWS.TXT: 30 lines, then ESC Y to row 25 and BAD. The cursor stops at row 24 (index 23), BAD is written there;
    # the prompt, the command and the day-file line then scroll it up three rows, to index 20 (21 on 25 rows)
    ok = len(rows) > 24
    d5 = text_of(read_file(img, "SR5.TXT", 5))
    rows5 = [] if d5 is None else [l.rstrip() for l in d5.split("\r\n")][1:]
    # the status RSP fills the line from the console's TMP: console, user, list device and drive (console 1's
    # user number starts as 1)
    return [("row 25 shows the status line (RSP) after scrolling and a cursor move to row 25",
             ok and re.fullmatch(r"MP/M-86  Console 0  User 0  Printer 0  Drive [AC]:", rows[24]), shown),
            ("a console that is not shown has its status line too",
             len(rows1) > 24 and re.fullmatch(r"MP/M-86  Console 1  User 1  Printer 0  Drive [AC]:", rows1[24]),
             "no sr1 dump" if d1 is None else "rows: %r" % rows1[-3:]),
            ("USER 5 shows in the status line", len(rows5) > 24 and rows5[24].startswith("MP/M-86  Console 0  User 5  "),
             "no sr5 dump" if d5 is None else "rows: %r" % rows5[-3:]),
            ("the screen scrolls inside the first 24 rows", ok and rows[19] == "LINE30", shown),
            ("a cursor move to row 25 stops at row 24", ok and rows[20] == "BAD", shown),
            ("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran")]


def check_statusrow16(img):
    """-> list of (check, ok, detail): the status line with 10 consoles; 9 is on the shared page when shown and in RAM
    when hidden."""
    res = []
    for dump, n, label in (("s0", 0, "console 0"), ("s9", 9, "console 9 while hidden"), ("s9b", 9, "console 9 while shown")):
        d = screen(img, dump)
        rows = [] if d is None else [l.rstrip() for l in d.split("\r\n")][1:]
        # a console's user number starts as its number; console 9 is set to user 0 just before the last dump, and the
        # line follows within a second or two, so either number may show then
        want = r"MP/M-86  Console %d  User (%d|0)  Printer 0  Drive A:" % (n, n)
        res.append(("the status line of %s" % label, len(rows) > 24 and re.fullmatch(want, rows[24]) is not None,
                    "no %s dump" % dump if d is None else "expected %r, row 25: %r" % (want, rows[24:25])))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


def check_sysgen(img):
    """-> list of (check, ok, detail): a system generated with tests/sysgen-test.ini."""
    res = []
    d = screen(img, "vd")
    rows = [] if d is None else d.split("\r\n")[1:]
    res.append(("consoles start as VT100s", len(rows) > 9 and rows[9].rstrip() == "VTDEFAULT",
                "no vd dump" if d is None else "rows: %r" % [r for r in rows if r.strip()][:6]))
    c7, stat = screen(img, "c7") or "", screen(img, "stat") or ""
    tail = lambda t: "screen: " + " | ".join(l.rstrip() for l in t.split("\r\n") if l.strip())[-300:]

    def add(label, ok, text):
        res.append((label, bool(ok), tail(text)))

    add("the eighth console runs commands", "HELLO    TXT" in c7, c7)
    add("MPMSTAT shows eight consoles", "[07]      - Tmp7" in stat, stat)
    add("memory partitions as set", "2000   2000" in stat and "8000   2000" in stat and "9000" not in stat, stat)
    add("day file logging is off", c7 and "A:SCR.CMD" not in c7 + stat, c7 + stat)
    system = read_file(img, "MPM.SYS") or b""
    res.append(("CLOCK left out of MPM.SYS", system and b"CLOCK" not in system, "MPM.SYS still names CLOCK"))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


def check_consoles16(img):
    """-> list of (check, ok, detail). All 16 consoles each ran CONSOLE on a hidden screen; console 0 then dumped
    every screen (zN, N in hexadecimal) after consoles 7 to 15 had each been shown in turn (the shared page and
    the RAM buffers swap), and the screens of consoles 9 and 15 (sN) while they were shown."""
    res = []
    for k in range(16):
        h = "%x" % k
        for dump, what in (("z" + h, "after the switches"), ("s" + h, "while shown")):
            if dump[0] == "s" and k not in (9, 15):
                continue
            t = screen(img, dump)
            nums = re.findall(r"Console =\s+(\d+)", t or "")
            res.append(("console %d %s" % (k, what), nums == [str(k)],
                        "no %s dump" % dump if t is None else "numbers on the screen: %s" % (nums or "none")))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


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


# the keys pressed in 86Box's window once the system is up (tests/keys_host.py). Phase 1: console 0 gets a command
# line that is left unfinished (letters, digits, shifted symbols, two backspaces), Alt-F2 shows console 1, which
# dumps console 0's page, Alt-F1 comes back and ^X cancels the line. Phase 2: VTTEST collects up, left, F1, home,
# delete and up again, then F1, F2, F3, F4 and F8 on the H19 (the "terminal" suite's keys, pressed for real).
REALKEYS = ("abc XYZ 0123456789 !@#$%^&*(){BS}{BS}{WAIT 1}"
            "{ALT+F2}{WAIT 3}user 0{ENTER}{WAIT 3}scr d p0 0{ENTER}{WAIT 8}"
            "{ALT+F1}{WAIT 3}{CTRL+X}{WAIT 1}scr d k1{ENTER}{WAIT 5}"
            "term h19{ENTER}{WAIT 2}scr c{ENTER}{WAIT 3}vttest{ENTER}{WAIT 8}"
            "{UP}{WAIT 3}{LEFT}{WAIT 3}{F1}{WAIT 3}{HOME}{WAIT 3}{DEL}{WAIT 3}{UP}{WAIT 5}"
            "{F1}{WAIT 3}{F2}{WAIT 3}{F3}{WAIT 3}{F4}{WAIT 3}{F8}{WAIT 5}"
            "scr d done{ENTER}")


# The M24 ROM turns the key codes into characters with its own layout (docs/research/olivetti-m24.md): the character it
# gives for the key whose US-keyboard character is the first one. Characters not listed are the same.
M24_LAYOUT = {'@': '"', '^': '&', '&': "'", '*': '(', '(': ')', ')': '_', '=': '^', '[': '@', ']': '[', "'": ':',
              '`': ']', '_': '=', '+': '~', '{': '`', '}': '{', ':': '+', '"': '*', '~': '}'}


def keys_for_machine(script, machine):
    """SCRIPT (see tests/keys_host.py) with each typed character replaced by the key that gives that character on MACHINE."""
    if machine != "m24":
        return script
    need = {w: u for u, w in M24_LAYOUT.items()}
    press = lambda u: {"{": "{SHIFT+[}", "}": "{SHIFT+]}"}.get(u, u)
    parts = re.split(r"(\{[^}]*\})", script)
    return "".join(p if p.startswith("{") else "".join(press(need.get(c, c)) for c in p) for p in parts)


def realkeys16_script():
    """Each of the 16 consoles in turn: its Alt key (Alt-F1..F10 for 0..9, Alt-1..6 for 10..15), then `scr d cN N`
    dumps its page: the status row says which console it is."""
    out = ""
    for k in range(16):
        out += "{ALT+%s}{WAIT 3}user 0{ENTER}{WAIT 3}scr d c%x %x{ENTER}{WAIT 5}" % ("F%d" % (k + 1) if k < 10 else str(k - 9), k, k)
    return out + "{ALT+F1}{WAIT 3}scr d done{ENTER}"


def check_realkeys(img):
    """-> list of (check, ok, detail). p0 is console 0's page as console 1 dumped it (after the typing and two
    backspaces), k1 console 0 after Alt-F1 and ^X, VTKEYS.DAT what VTTEST received from the real cursor and
    function keys."""
    p0, k1 = screen(img, "p0"), screen(img, "k1")
    res = []
    line = next((l for l in (p0 or "").splitlines() if "ABC" in l.upper()), "")
    res.append(("letters, digits and shifted symbols reached console 0", "ABC XYZ 0123456789 !@#$%^&*" in line.upper(),
                "no p0 dump" if p0 is None else "console 0's line was %r" % line))
    res.append(("two backspaces removed the last two characters", p0 is not None and "&*(" not in line and "&*" in line,
                "console 0's line was %r" % line))
    res.append(("Alt-F2 showed console 1, and the keys typed there ran", p0 is not None, "no p0 dump: nothing ran on console 1"))
    res.append(("the keys typed on console 1 stayed off console 0", k1 is not None and not re.search(r">\s*(user 0|scr d p0)", k1, re.I),
                "no k1 dump" if k1 is None else "console 1's commands showed on console 0"))
    res.append(("Alt-F1 came back to console 0 and its keys ran", k1 is not None and "SCR D K1" in k1.upper(),
                "the command typed on console 0 never ran"))
    got = read_file(img, "VTKEYS.DAT")
    res.append(("cursor, function and editing keys (up, left, F1, home, delete, up; H19 F1 to F4 and F8) as the terminal suite's", got is not None and got.startswith(VT_KEYS),
                "no VTKEYS.DAT" if got is None else "expected %r, got %r" % (VT_KEYS, got[:len(VT_KEYS)])))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


# for the keydump suite: KEYDUMP collects the BIOS keyboard buffer words of these keys in order, ending with Ctrl-Q
KEYDUMP_KEYS = ("keydump{ENTER}{WAIT 6}aZ1!@#$%^&*()-=[];',./`\\_+{SHIFT+[}{SHIFT+]}:\"<>?~|"
                "{BS}{TAB}{ENTER}{ESC}{SPACE}{F1}{F2}{F3}{F4}{F5}{F6}{F7}{F8}{F9}{F10}{F11}{F12}"
                "{UP}{DOWN}{LEFT}{RIGHT}{HOME}{END}{PGUP}{PGDN}{INS}{DEL}{CTRL+Q}{WAIT 4}scr d done{ENTER}")
KEYDUMP_NAMES = ("a Z 1 ! @ # $ % ^ & * ( ) - = [ ] ; ' , . / ` \\ _ + { } : \" < > ? ~ | "
                 "BS TAB ENTER ESC SPACE F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 UP DOWN LEFT RIGHT HOME END PGUP PGDN INS DEL ^Q").split()


def keydump_words(img):
    """-> the (ASCII, scan) pairs KEYDUMP stored, or None."""
    d = read_file(img, "KEYS.DAT")
    return None if d is None else [(d[i], d[i + 1]) for i in range(0, 128, 2)]


def check_keydump(img):
    """-> list of (check, ok, detail): the words of the keys pressed; prints the table (key, ASCII, scan)."""
    w = keydump_words(img)
    if w is not None:
        for n, (a, s) in zip(KEYDUMP_NAMES, w):
            print("  key %-6s ASCII %02X scan %02X" % (n, a, s))
    return [("KEYDUMP stored the keys, ending with Ctrl-Q", w is not None and any(a == 0x11 for a, _ in w),
             "no KEYS.DAT" if w is None else "no Ctrl-Q in %d words" % len(w))]


def check_realkeys16(img):
    """-> list of (check, ok, detail). Every console was shown by its own Alt key and dumped its own page."""
    res = []
    for k in range(16):
        t = screen(img, "c%x" % k)
        nums = re.findall(r"Console\s+(\d+)", t or "")
        res.append(("%s showed console %d, and its keys ran" % ("Alt-F%d" % (k + 1) if k < 10 else "Alt-%d" % (k - 9), k),
                    nums == [str(k)], "no dump" if t is None else "the status row says console %s" % (nums or "none")))
    res.append(("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran"))
    return res


SUITES = {
    "concurrency": {"image": "mpm86-pc1640-test.img", "marker": "RESULT.TXT", "timeout": 200},
    # real key presses sent to 86Box's window (ticket 38; tests/keys_host.py): the AT's or the PC's own keyboard path
    "realkeys": {"image": "mpm86-pc1640-realkeys.img", "marker": "DONE.TXT", "timeout": 700, "keys": REALKEYS},
    "keydump": {"image": "mpm86-pc1640-keydump.img", "marker": "DONE.TXT", "timeout": 300, "keys": KEYDUMP_KEYS},
    "realkeys16": {"image": "mpm86-pc1640-realkeys16.img", "marker": "DONE.TXT", "timeout": 1100, "keys": realkeys16_script()},
    "consoles": {"image": "mpm86-pc1640-consoles.img", "marker": "DONE.TXT", "timeout": 400},
    "consoles16": {"image": "mpm86-pc1640-consoles16.img", "marker": "DONE.TXT", "timeout": 700},
    "hdboot": {"image": "mpm86-pchd-hdboot.img", "marker": "DONE.TXT", "timeout": 400},
    "hdfull": {"image": "mpm86-pchd-hdfull.img", "marker": "DONE.TXT", "timeout": 400},
    # two boots: hdp1 changes files; its MPM.SYS is then replaced by hdp2's and the disk is booted again
    "hdpersist": {"image": "mpm86-pchd-hdp1.img", "image2": "mpm86-pchd-hdp2.img", "marker": "DONE.TXT", "marker2": "DONE2.TXT", "timeout": 400},
    "serial": {"image": "mpm86-pc1640-serial.img", "marker": "DONE.TXT", "timeout": 500},
    "noprinter": {"image": "mpm86-pc1640-noprinter.img", "marker": "DONE.TXT", "timeout": 300, "printer": False},
    "timing": {"image": "mpm86-pc1640-timing.img", "marker": "DONE.TXT", "timeout": 300, "pipe": 1, "host": "timing_host"},
    "maxmem": {"image": "mpm86-pc1640-maxmem.img", "marker": "DONE.TXT", "timeout": 300},
    "sysgen": {"image": "mpm86-pc1640-sysgen.img", "marker": "DONE.TXT", "timeout": 400},
    "statusrow": {"image": "mpm86-pc1640-statusrow.img", "marker": "DONE.TXT", "timeout": 300},
    "statusrow16": {"image": "mpm86-pc1640-statusrow16.img", "marker": "DONE.TXT", "timeout": 400},
    "parallel": {"image": "mpm86-pc1640-parallel.img", "marker": "DONE.TXT", "timeout": 500},
    "terminal": {"image": "mpm86-pc1640-terminal.img", "marker": "DONE.TXT", "timeout": 300},
    # needs the user's Kermit sources (docs/kermit.md); a host Kermit (tests/kermit_host.py) is on COM1
    "kermit": {"image": "mpm86-pc1640-kermit.img", "marker": "DONE.TXT", "timeout": 600, "add": "build/kermit-add",
               "prepare": ["tools/build_kermit.py", "--out", "build/kermit-add/KERMITPC.CMD"], "pipe": 1},
    "kermit2": {"image": "mpm86-pc1640-kermit2.img", "marker": "DONE.TXT", "timeout": 600, "add": "build/kermit-add",
                "prepare": ["tools/build_kermit.py", "--out", "build/kermit-add/KERMITPC.CMD"], "pipe": 2},
    # needs the user's WordStar: python tools/install_wordstar.py
    "wordstar": {"image": "mpm86-pchd-wordstar.img", "marker": "DONE.TXT", "timeout": 500, "add": "build/apps/wordstar"},
    "wsshare": {"image": "mpm86-pchd-wsshare.img", "marker": "DONE.TXT", "timeout": 500, "add": "build/apps/wordstar"},
    "hddrives": {"image": "mpm86-pchd-hddrives.img", "marker": "DONE.TXT", "timeout": 600, "floppy_b": True},
    "dbase": {"image": "mpm86-pchd-dbase.img", "marker": "DONE.TXT", "timeout": 500, "add": "build/apps/dbase"},
    "turbo": {"image": "mpm86-pchd-turbo.img", "marker": "DONE.TXT", "timeout": 300, "add": "build/apps/tp3"},
    "zork": {"image": "mpm86-pchd-zork.img", "marker": "DONE.TXT", "timeout": 400, "add": "build/apps/zork"},
    "utils": {"image": "mpm86-pc1640-utils.img", "marker": "DONE.TXT", "timeout": 900},
}


def check_timing(img, peer):
    """-> list of (check, ok, detail): TIMING (tests/TIMING.A86) sent a byte on COM1 every 10 s of MP/M time (500
    ticks, 8 bytes); the host noted when each arrived. The ticks come from the timer the XIOS reprogrammed to
    50 a second, so the gaps show it against the host's clock (86Box runs the emulated machine at its own pace)."""
    st = peer.get("stamps", [])
    gaps = [b - a for a, b in zip(st, st[1:])]
    shown = "gaps %s%s" % (" ".join("%.2f" % g for g in gaps), "; " + peer["error"] if "error" in peer else "")
    total = sum(gaps)
    return [("all 8 bytes arrived", len(st) == 8, shown),
            ("every gap is 10 s +-5%", len(gaps) == 7 and all(9.5 <= g <= 10.5 for g in gaps), shown),
            ("70 s of MP/M time took 70 s of the wall clock +-2%% (%.2f s)" % total, len(gaps) == 7 and 68.6 <= total <= 71.4,
             "%.2f s in all" % total),
            ("(suite finished)", bool(dir_entries(img, "DONE.TXT")), "the last command never ran")]


def check_kermit(img, peer, timed=False):
    """-> list of (check, ok, detail): Kermit received the host's file and sent it back. Plain: it could not be
    aborted, and CONNECT passes text. TIMED (suite kermit2): on COM2, and it spoke up by itself when the host
    went silent."""
    from kermit_host import HOLD, test_data
    data, got = test_data(), peer.get("received", b"")
    on_disk = read_file(img, "UP.BIN") or b""
    log = peer.get("log", [])
    detail = "%s; %d retries; %s" % (peer.get("error", "no error"), len(log), "; ".join(log[-4:]))
    print("  host: %d packets had to be repeated" % len(log))
    results = [("the host sent UP.BIN and every packet was acknowledged", peer.get("sent", False), detail),
               ("UP.BIN on the disk is what was sent", on_disk[:len(data)] == data,
                "%d bytes, first difference at %s" % (len(on_disk), next((i for i, (x, y) in
                 enumerate(zip(on_disk, data)) if x != y), "the end"))),
               ("Kermit sent UP.BIN back unchanged", got[:len(data)] == data and len(got) < len(data) + 128,
                "%d bytes; %s" % (len(got), detail))]
    if timed:
        shown = (screen(img, "sh") or "").upper()
        results.append(("SHOW names COM2 and 1200 baud", "COM2" in shown and "1200" in shown, shown.strip()[-300:]))
        for key, kind, seq, what in (("nak", "N", HOLD + 1, "receiving: the PC asked again"),
                                     ("resend", "D", HOLD, "sending: the PC sent the packet again")):
            secs, k, n = peer.get(key, (0, None, None))
            print("  %s after %.1f s of silence" % (what, secs))
            results.append((what + " by itself, in 3 to 10 s (the host asked for 5)",
                            k == kind and n == seq and 3 <= secs <= 10, "%s %s after %.1f s" % (k, n, secs)))
        return results
    connected = screen(img, "ct") or ""
    aborted = screen(img, "ab") or ""
    return results + [
        ("ABORT from console 1 left Kermit running", "ABORT" in aborted.upper() and peer.get("sent", False),
         aborted.strip()[-200:]),
        ("CONNECT: what was typed reached the host", b"to-host\r" in peer.get("typed", b""),
         repr(peer.get("typed", b"")[-80:])),
        ("CONNECT: what the host wrote is on the screen", "FROM-HOST" in connected, connected.strip()[-200:])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="concurrency", choices=list(SUITES))
    ap.add_argument("--image")
    ap.add_argument("--timeout", type=int)
    ap.add_argument("--build", action="store_true", help="build the suite's image(s) first (build.py)")
    ap.add_argument("--keep-open", action="store_true")
    ap.add_argument("--run", action="store_true", help="start the machine on the real image for interactive use (no suite)")
    ap.add_argument("--hd", action="store_true", help="boot the hard-disk image (build.py --hd --test ...), no floppy")
    ap.add_argument("--machine", default=machines.DEFAULT, choices=list(MACHINES),
                    help="the machine to build for and run (tools/machines.py; default %s)" % machines.DEFAULT)
    ap.add_argument("--date", metavar="YYYY-MM-DD",
                    help="start the M24's clock chip at noon on this date (86Box; with --suite hdfull: TOD must show it)")
    ap.add_argument("--drive-a", choices=machines.FLOPPY_FORMATS, default="360",
                    help="drive A: is a floppy drive of this size in KB and boots a disk of that size (builds with --drive-a)")
    ap.add_argument("--drive-b", choices=machines.FLOPPY_FORMATS, default="360",
                    help="hddrives: drive B: is a floppy drive of this size in KB with a disk of that size (builds with --drive-b)")
    ap.add_argument("--emulator", choices=list(EMULATORS), default="86box",
                    help="86box (default), or pce: PCE configured as an Olivetti M24 (vendor/pce-0.2.2-xt-m24; implies "
                    "--machine m24; ticket 36)")
    ap.add_argument("--fdd", choices=["525_2dd", "525_2hd", "35_2dd", "35_2hd"],
                    help="86Box drive type of drive A: (default: the machine's own, 360K)")
    a = ap.parse_args()
    emulator = EMULATORS[a.emulator]
    emulator.validate(a)
    SETUP.machine = a.machine
    if a.date:
        SETUP.date = datetime.date.fromisoformat(a.date)
    SETUP.fdd = a.fdd
    SETUP.drive_a, SETUP.drive_b = a.drive_a, a.drive_b
    suite = SUITES[a.suite]
    if a.build:
        tests = {"hdpersist": ["hdp1", "hdp2"], "concurrency": [""]}.get(a.suite, [a.suite])
        if suite.get("prepare"):
            os.makedirs(os.path.join(ROOT, suite["add"]), exist_ok=True)
            if subprocess.run([sys.executable] + suite["prepare"], cwd=ROOT).returncode:
                sys.exit("build failed")
        for t in tests:
            cmd = [sys.executable, os.path.join(ROOT, "tools", "build.py")] + (["--hd"] if a.hd else []) + ["--machine", a.machine, "--drive-a", a.drive_a, "--drive-b", a.drive_b, "--test"] + ([t] if t else [])
            for folder in suite.get("add", "").split():
                cmd += ["--add", os.path.join(ROOT, folder)]
            if subprocess.run(cmd).returncode:
                sys.exit("build failed")
    if a.hd:
        SETUP.volume = cpmdisk.FORMATS["hd"]
    elif a.drive_a != "360":
        SETUP.volume = cpmdisk.FORMATS[a.drive_a]
    elif a.suite in ("hdpersist", "wordstar", "wsshare", "hddrives", "dbase", "turbo", "zork"):
        sys.exit("--suite %s needs --hd" % a.suite)
    bdir = machines.build_dir(a.machine, a.hd, a.drive_b, a.drive_a)
    SETUP.build = bdir
    if a.run:
        if a.build:
            sys.exit("--run starts a built image: build it with tools/build.py [--hd] [--freshbuild FILE]")
        image = a.image or os.path.join(bdir, machines.image_name(a.machine, a.hd, "mpm86-pchd.img" if a.hd else "mpm86-pc1640.img"))
        if not os.path.exists(image):
            sys.exit("%s not found: build it first with tools/build.py [--hd] [--freshbuild FILE]" % image)
        work = os.path.join(ROOT, "build", "run-" + machines.tag(a.machine, a.hd))     # configuration, CMOS and printer file
        os.makedirs(work, exist_ok=True)
        emulator.interactive = True
        proc = emulator.launch(work, image, a.hd, None, True, False)
        print("%s on %s (process %d): %s; close the emulator to finish" % (a.machine, emulator.name, proc.pid, image), flush=True)
        sys.exit(proc.wait())
    image = a.image or os.path.join(bdir, machines.image_name(a.machine, a.hd, suite["image"]))
    timeout = a.timeout or suite["timeout"]
    concurrency = a.suite == "concurrency"

    peer = {}

    def run_vm(image, marker):
        """Boot a throwaway copy of IMAGE until the file MARKER shows on it. -> (disk bytes, finished, seconds)"""
        work = os.path.join(ROOT, "build", "test86")
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work, exist_ok=True)
        img_path = os.path.join(work, "test.img")
        shutil.copyfile(image, img_path)
        floppy_b = None
        if suite.get("floppy_b"):
            floppy_b = os.path.join(work, "floppyb.img")
            floppy = cpmdisk.Volume(cpmdisk.blank(cpmdisk.FORMATS[SETUP.drive_b]))
            floppy.put("ONFLOPPY.TXT", FLOPPY_TEXT)
            floppy.put("USER1.TXT", USER1_TEXT, user=1)
            floppy.put("TWOENT.DAT", TWOENT)
            if SETUP.drive_b != "360":
                floppy.put("FILLBIG.DAT", FILLBIG)
            floppy.put("WILDMID.DAT", MID)
            floppy.put("WILDBIG.DAT", TWOENT)
            cpmdisk.save(floppy_b, floppy.img)
            hd = cpmdisk.load(img_path)
            hd.put("BIG.DAT", BIG)
            cpmdisk.save(img_path, hd.img)
        line = suite.get("pipe", False)         # the COM port with a program of ours at the other end
        emulator.seconds = timeout
        emulator.suite = a.suite
        proc = emulator.launch(work, img_path, a.hd, floppy_b, suite.get("printer", True), line)
        t0 = time.time()
        img = b""
        finished = False
        stop = threading.Event()
        if suite.get("keys"):
            def press_keys():
                while not stop.is_set():
                    try:
                        if dir_entries(open(img_path, "rb").read(), "READY.TXT"):
                            break
                    except OSError:
                        pass
                    stop.wait(2)
                else:
                    return
                stop.wait(3)
                sys.path.insert(0, os.path.join(ROOT, "tests"))
                import keys_host
                hwnd = keys_host.find_window(proc.pid)
                if hwnd is None:
                    print("keys: no 86Box window found", flush=True)
                    return
                print("keys: the system is up; pressing keys in window %#x" % hwnd, flush=True)
                try:
                    keys_host.Keys(hwnd).play(keys_for_machine(suite["keys"], SETUP.machine), stop)
                    print("keys: done", flush=True)
                except keys_host.KeysLost as e:
                    print("keys: stopped: %s (leave the keyboard alone while this suite runs)" % e, flush=True)
            threading.Thread(target=press_keys, daemon=True).start()
        if line:
            peer.clear()
            target, extra = emulator.serial_host(a.suite, suite, work, line)
            talk = threading.Thread(target=target, args=(stop, peer) + extra, daemon=True)
            talk.start()
        try:
            while time.time() - t0 < timeout + (60 if emulator.name == "mame" else 0):
                time.sleep(5)
                if proc.poll() is not None:         # the emulator ended by itself (MAME's -seconds_to_run)
                    emulator.sync(img_path)
                    img = open(img_path, "rb").read()
                    finished = bool(dir_entries(img, marker))
                    break
                try:
                    emulator.sync(img_path)
                    img = open(img_path, "rb").read()
                except OSError:
                    continue
                if dir_entries(img, marker) and (not concurrency or read_file(img, marker)):
                    finished = True
                    time.sleep(3)           # let the last sectors land
                    emulator.sync(img_path)
                    img = open(img_path, "rb").read()
                    break
        finally:
            stop.set()
            if line:
                talk.join(10)
            if not a.keep_open:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(proc.pid)], capture_output=True)
                else:
                    proc.terminate()
                try:
                    proc.wait(10)
                except subprocess.TimeoutExpired:
                    proc.kill()
        return img, finished, time.time() - t0

    if a.suite == "hdpersist":
        img1, fin1, t1 = run_vm(image, suite["marker"])
        print(f"[{t1:.0f} s] boot 1 {'finished' if fin1 else 'TIMED OUT'}")
        if not fin1:
            print("FAIL: the first boot did not finish")
            sys.exit(1)
        img2 = swap_file(img1, open(os.path.join(bdir, machines.image_name(a.machine, a.hd, suite["image2"])), "rb").read(), "MPM.SYS")   # new autotype text
        p2 = os.path.join(ROOT, "build", "test86-phase2.img")
        open(p2, "wb").write(img2)
        img2, fin2, t2 = run_vm(p2, suite["marker2"])
        print(f"[{t2:.0f} s] boot 2 {'finished' if fin2 else 'TIMED OUT'}")
        results = check_hdpersist(img1, img2)
        for name, ok, detail in results:
            print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  - {detail}" if not ok and detail else ""))
        sys.exit(0 if all(ok for _, ok, _ in results) else 1)

    img, finished, elapsed = run_vm(image, suite["marker"])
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
    checks = {"consoles": check_consoles, "realkeys": check_realkeys, "keydump": check_keydump, "realkeys16": check_realkeys16, "consoles16": check_consoles16, "hdboot": check_hdboot, "hdfull": check_hdfull, "utils": check_utils,
              "terminal": check_terminal, "statusrow": check_statusrow, "statusrow16": check_statusrow16, "sysgen": check_sysgen, "maxmem": check_maxmem, "noprinter": check_noprinter, "wordstar": check_wordstar,
              "wsshare": check_wsshare, "hddrives": check_hddrives, "dbase": check_dbase, "turbo": check_turbo, "zork": check_zork}
    captured = lambda n: (open(os.path.join(ROOT, "build", "test86", n), "rb").read()
                          if os.path.exists(os.path.join(ROOT, "build", "test86", n)) else b"")
    if a.suite == "parallel":
        results = check_parallel(img, captured("parallel.txt"), captured("serial.txt"))
    elif a.suite == "timing":
        results = check_timing(img, peer)
    elif a.suite in ("kermit", "kermit2"):
        results = check_kermit(img, peer, a.suite == "kermit2")
    elif a.suite == "serial":
        results = check_serial(img, captured("serial.txt"), captured("parallel.txt"))
    else:
        results = checks[a.suite](img)
    print(f"[{elapsed:.0f} s] {'suite finished' if finished else 'TIMED OUT after %d s' % timeout}")
    for name, ok, detail in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  - {detail}" if not ok and detail else ""))
    sys.exit(0 if all(ok for _, ok, _ in results) else 1)


if __name__ == "__main__":
    main()
