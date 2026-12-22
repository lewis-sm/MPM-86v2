# MAME as a second emulator (ticket 24, 2026-12-22)

The PC1640 images boot and pass the suites under MAME (first 0.271, then rerun on 0.289 with every image rebuilt; `pc1640` driver, `src/mame/amstrad/pc1512.cpp`), a second emulator written independently of 86Box. `tools/test86.py --emulator mame` runs them. MAME and its ROM sets are the owner's and are not part of the repository (MAME is free software, but its ROM sets are not, and nothing here redistributes either); point `MPM_MAME` at `mame.exe`, or put it on the PATH or in `vendor/mame`. Its `roms` folder must be beside `mame.exe`.

## What it needs

| Piece | MAME's name | Notes |
|---|---|---|
| machine | `pc1640` | the Amstrad ROM set `pc1640.zip` (BIOS 8809) and `pc1640_iga.zip` (the video chip); `mame -verifyroms pc1640` says "good" |
| floppy drives | built in: two 5.25" 360K | drive B: is an option, `-ic112:1 525dd` |
| hard disk | `-isa1 hdc -hard1 FILE` | the "Fixed Disk Controller Card", ROM set `isa_hdc.zip`. The driver's own card, `wdxt_gen`, needs a ROM set (`wdxt_gen`) that the owner's `roms` folder does not have |
| keyboard, video, serial, parallel | built in | |

A bare boot: `mame pc1640 -rompath ROMS -flop1 mpm86-pc1640.img -window`. The floppy image is used as it is, and MAME writes into the file as it runs, so the harness can watch for the end marker as it does for 86Box.

## The hard disk is a CHD

MAME takes a hard disk as a CHD (its own container), as `.chd`, `.hd`, `.hdv`, `.2mg` or `.hdi`. Two things follow:

- A plain `.hd` copy of our image boots the loader, which then says "The File MPM.SYS Not Found On This Disk": MAME gives a raw file a geometry of its own. The image has to go into a CHD with the machine's geometry: `chdman createhd -i IMAGE -o x.chd -c none --chs 615,4,17 -ss 512` (615 cylinders for the 20 MB disk; the heads come from the profile's `hd_heads`). That boots.
- MAME writes into the uncompressed CHD as it runs, but `chdman` cannot open the file while MAME has it (permission denied). So the harness cannot watch an HD run for its end marker: it runs MAME for the suite's timeout in emulated time (`-seconds_to_run`; MAME with `-video none -nothrottle` is 6 to 7 times faster than the clock, so a 400 s suite takes about a minute), lets it exit, extracts the CHD (`chdman extracthd`) into the plain image and judges that.

`--run` on an HD image under MAME opens the conversion copy (`build/run-pchd/test.chd`), not the real image: what you do on the disk is not in the image.

## Results

All with the unchanged XIOS. The first pass (0.271) used images built 17 to 21 December; the second (0.289, 2026-12-22) rebuilt the utils and HD suite images first. Both give the same results, except that `utils` passes completely on fresh images. The differences below are the same on 0.289: the BIOS still gives no date (and the century register still reads 0) and the printer status still reads 5Fh (busy).

| Suite | MAME | Time on MAME | 86Box |
|---|---|---|---|
| concurrency, consoles, consoles16, statusrow, statusrow16, terminal, sysgen, maxmem, noprinter | PASS | 20 to 60 s | PASS |
| utils | PASS (on the old image, 0.271: all but GENDEF, GENSYS (pointer) and MPMLDR (pointer), which fail the same way on 86Box with that image: it was older than the checks) | 79 to 84 s | 465 s |
| hdboot, hdfull, hddrives, hdpersist | PASS (hdfull: see the clock) | 64 to 101 s | PASS |
| parallel | cannot run (below) | | PASS |
| serial, timing, kermit, kermit2 | not tried: their other end is a Windows named pipe that MAME has no counterpart for here | | PASS |
| realkeys, realkeys16 | not applicable: the keys go to 86Box's window | | PASS |
| wordstar, wsshare, dbase, zork | not tried: need the user's applications and a build (Docker) | | |

The concurrency and consoles suites passing on a second emulator is the point of the ticket: the 8259 interrupts, the 8253 timer, the floppy and hard-disk controllers, the EGA text modes and the keyboard-less autotype all behave the same, so none of the XIOS's results depend on a quirk of 86Box.

## Differences from 86Box, and whose they are

1. **The BIOS gives the XIOS no date.** `TOD` shows `Tue 01/01/80` under MAME: the XIOS (`pcclock`, `xios/XIOS.A86`) asks the BIOS for the date (INT 1Ah function 4) and leaves the date alone unless the year is 1978 to 2077. MAME's MC146818 holds the right date and time (read through ports 70h/71h: year 26, month 12, day 22) but its century register, 32h, is 0, so the BIOS returns year 0026. The BIOS's own start-up banner shows the right date, so it does not depend on the century. This is not traced in the BIOS code: it fits what was read (the chip's registers, the date TOD shows) but is the likeliest cause, not a proven one. Cause: the emulator, in this sense: the chip's century byte is ordinary RAM that nothing sets in MAME's driver. Whether a real PC1640 has it set is not known, and the XIOS cannot tell: a PC1640 whose century byte is 0 (a new battery, or a chip cleared by a setup program) would start MP/M at 1 January 1978 too. See "Not done" below. The XIOS takes date and time together or not at all, so the time of day starts at 00:00:00 too. The `hdfull` suite on MAME therefore checks that `TOD` keeps its start date (`01/01/80`) instead of the host's.

   **Century byte: first guess, not the cause.** The century register is 0, so a BIOS that built the year from it would give 0026. A XIOS fallback for that (a century of 0 read with a pivot: 78 to 99 as 19xx, 00 to 77 as 20xx) was tried on 2026-12-22 and changed nothing: `TOD` still showed `01/01/80`, so it was reverted. Tracing INT 1Ah in MAME's debugger (a breakpoint on the BIOS handler at FC00:0CD6) showed the BIOS handler called four times at start-up (function 2, 4, 4, 2); the one return value read, the first function 2, was CX = 0, DX = 0 with the carry flag set, which the XIOS counts as a clock that is not running. The XIOS's own calls were not read back, so it is not proven that they fail the same way, nor why the BIOS fails (86Box's BIOS answers). Open: what the PC1640 BIOS wants of the clock chip's registers or RAM before it answers.
2. **The parallel port is always busy.** The driver reads the status port without inverting the busy line (`m_centronics_busy << 7`, `pc1512.cpp`), so bit 7 is 0 ("busy") whatever the printer does, and the XIOS's list driver (it waits for 80h, "not busy", before it sends a character) waits for ever: `PIP LST:` never finishes. Cause: the emulator, or a real PC1512/1640 difference the driver follows; not tried on a real machine. `noprinter` passes because its purpose, a printer that is not ready, is what MAME shows. The `parallel` suite is switched off for MAME.
3. **Floppy and hard disk speed.** MAME's disk timing differs from 86Box's, and with `-nothrottle` it runs 6 to 7 times faster than the clock (86Box runs at the clock). The suites' own timeouts are in emulated seconds, so they hold. Nothing in them depended on the speed: the timing suite's serial figures are 86Box's and were not run.
4. **Second floppy drive and printer are options.** `-ic112:1 525dd` adds drive B:; `-centronics printer -prin FILE` writes what the program prints to FILE, which must exist.
5. **The raw hard-disk geometry** and the **CHD that `chdman` cannot read while MAME runs** (above) are MAME's way of holding disks, not ours.

None of the five is a known fault of the XIOS.

## The Olivetti M24 (information only)

MAME 0.289 has an `m24` driver (`src/mame/olivetti/m24.cpp`, ROM set `m24` with `cga_m24`, `m24_kbd` and `m24_z8000`), but marks it `preliminary`, so what follows is for information, not a validated result. `--emulator mame --machine m24` runs the floppy images:

- The M24 BIOS stops at "Select Alternate CPU (y/n)?" (the optional Z8000 board) and waits for a key. `tests/mame_m24.lua` presses `n` after 25 s of emulated time (MAME's natural keyboard); with it the image boots to `0A>`.
- Passing: concurrency, consoles, consoles16, statusrow, statusrow16, terminal, sysgen, maxmem, noprinter, utils (utils and statusrow16 on freshly built images), each in 24 to 69 s.
- Not set up: the hard disk (the driver has no internal controller; a `hdc` card is an ISA option and is untried), the printer, and the clock (the XIOS reads the M24's clock chip itself and only `hdfull` checks the date).

## Not done

- The 286 and 386 ATs (`ibm5170` is in the folder; its BIOS needs the CMOS set up, which the harness does for 86Box in `at_cmos`).
- The M24 hard disk and clock.
- A serial line (a socket or a pty through `-rs232`) for serial, timing and Kermit.
