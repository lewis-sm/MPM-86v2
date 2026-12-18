# 22: Stress test on 286 machines (later)

**What to build:** Boot and run the system on one or more 286-class machines in 86Box (an AT-class machine, and if useful a faster one), still in real mode, to find where the OS as-is stops working. Expected differences to check, from our code: the AT keyboard path (8042 controller; our INT 09h hook assumes the BIOS ring buffer at 40:1A..3E and the XT scan-code behaviour), the cascaded second 8259 and different IRQ numbers (our PIC setup and the hard-disk controller IRQ), the CMOS clock (also relevant to ticket 16), the hard-disk interface (AT machines use a WD1003-style controller, not the XT WD1002A), floppy controller and 1.2 MB/1.44 MB drives (ticket 13 report), BIOS INT 13h behaviour and the private-stack BIOS gate, 286 real-mode instruction differences (shift counts masked to 5 bits, `push sp`), and timing-dependent code. Keep a log: each failure, its cause, and the fix or the reason it cannot be fixed without changing the OS.

**Blocked by:** 21 (machine profiles), 08

**Status:** done

**Priority:** low

- [x] At least one 286 machine profile boots to the prompt from floppy and from hard disk
- [x] Concurrency and consoles suites pass, or each failure has a recorded cause
- [x] Findings note listing every incompatibility and its fix or limit

## Comments
- 2026-11-25: this is where higher-capacity floppies (1.2 MB, 1.44 MB, and 720K as drive A or anywhere else) get tested. On the PC1640 target drive A stays 360K 5.25" (BIOS limit) and 720K is drive B only; do not change that default. See `docs/research/dos-media-and-1.44mb.md`. Machine profiles must therefore describe each drive's type and BIOS number.
- 2026-12-18: done with the `at286` profile (Award 286 BIOS, EGA, AT IDE) and [docs/research/at286.md](../../../docs/research/at286.md). Every suite run passes; the XIOS needed no change. Left untested and listed in the note: real keystrokes on the AT keyboard, 1.2 MB and 1.44 MB media (ticket 34), and a second 286 machine. 720K as drive A: and B: pass.
- Reference: the 86Box source is available read-only in `vendor/ref/86box` (`python tools/fetch.py --only 86box-src`); read `src/machine/` and `src/floppy/fdc.c` for what the emulated machine and controllers do before guessing. Ticket 24 covers MAME as a second emulator.
