# 21: Run on an Olivetti M24 and add machine profiles (later)

**What to build:** Make the build run on other 8086-class PCs of the era, starting with the Olivetti M24 in 86Box (8086 at a higher clock than the PC1640; check the exact clock and ROM in 86Box's machine list). First pass: boot the existing floppy and HD images unchanged and record what fails. Then introduce machine profiles, so the XIOS is built for a named machine from the same source (the way `drives.lib`/`bootcfg.lib` already select floppy or HD): video (M24 text modes and CRTC differ from the PC1640's CGA/EGA; our direct-video `conout` and display switching use B800h pages and 6845 registers), keyboard (INT 09h hook and BIOS ring buffer assumptions), floppy and hard-disk geometry and controller, and the timer/PIC setup. The point of the faster clock is to validate multi-tasking and clock handling: tick rate (we reprogram the 8253 to 50 Hz), the CLOCK RSP and TOD, timing margins in the BIOS gate, and any race that only shows with a faster CPU (the CTEST timing check and the consoles suite are the first tests).

**Blocked by:** 08 (stable build); useful input to 22 and 23

**Status:** done; floppy drive types tried (720K boots our 360K image, 1.2 MB does not get past the M24 BIOS diagnostics; a real 720K/1.2 MB format needs an XIOS definition, see the 2026-12-14 comment). `docs/research/olivetti-m24.md`

**Priority:** low

- [x] Findings note: what works unchanged on the M24, what breaks and why
- [x] Machine profile mechanism: `tools/machines.py`, `--machine` in `build_pc1640.py` and `test86.py`, `tools/build_m24.py`, `images/m24hd-default.json` (docs/machines.md); PC1640 still the default. The XIOS source has no per-machine switches yet (the head count is found at run time)
- [x] `tools/test86.py` can run a suite on a chosen 86Box machine (machine name and ROM in the config it writes)
- [x] Concurrency, consoles and HD suites pass on the M24, or each failure is explained in the note (`wsshare` and `dbase` fail on the PC1640 too: not the M24)
- [x] Timing check: tick rate and TOD advance correctly relative to wall clock on the faster machine (`--suite timing`: 70 s of MP/M time took 70.12 s on the M24, 70.13 s on the PC1640)

## Comments
- 2026-11-25: this is where higher-capacity floppies (1.2 MB, 1.44 MB, and 720K as drive A or anywhere else) get tested. On the PC1640 target drive A stays 360K 5.25" (BIOS limit) and 720K is drive B only; do not change that default. See `docs/research/dos-media-and-1.44mb.md`. Machine profiles must therefore describe each drive's type and BIOS number.
- Reference: the 86Box source is available read-only in `vendor/ref/86box` (`python tools/fetch.py --only 86box-src`); read `src/machine/` and `src/floppy/fdc.c` for what the emulated machine and controllers do before guessing. Ticket 24 covers MAME as a second emulator.
- 2026-12-11: first pass. Floppy suites pass unchanged; the hard disk needed the BIOS's head count (5 on the M24); the screen needs a font ROM; the date is wrong (MM58174, no year). Open: the date, the applications and the timing check beyond `SCR S`.
- 2026-12-13: the M24 date is read from the MM58174 directly (year modulo 8, window from `rtc_year0`); `hdfull` passes on both machines. Open: the applications on the M24 and the timing check beyond `SCR S`.
- 2026-12-14: the applications and the remaining suites pass on the M24; new `timing` suite (a byte on COM1 every 10 s of MP/M time, timed by the host); `hdboot`'s stale check fixed. Left: 720K and 1.2 MB floppy types, and `wsshare` (fails on both machines, not investigated).
- 2026-12-14 (later): `test86.py --fdd TYPE` sets drive A's 86Box type. M24 with `35_2dd` (720K) passes `concurrency` booting the 360K image; with `525_2hd` (1.2 MB) the BIOS stops at "Fixed Disk" in its diagnostics, before our boot sector (cause not investigated). Using a disk of 720K or 1.2 MB needs an XIOS definition (not started).
