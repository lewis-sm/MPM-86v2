# 23: Stress test on 386 (and later) machines, find the breaking point (later)

**What to build:** The same exercise on 386-class machines (and 486 if a profile is easy), aiming to find where the OS cannot be taken as-is. The OS is 8086 real-mode code, so the likely limits are: memory (MP/M-86 addresses 1 MB; anything above 640 KB/1 MB is unusable without a driver, so decide whether using the 640 KB to 1 MB range, and extended memory by a bank/XMS-style window, is in scope), CPU speed (delay loops, race conditions that were hidden at 4.77-8 MHz, the ISR stack use of the keyboard and clock hooks), 32-bit register state (our ISRs save only 16-bit registers, which is safe unless other code uses 386 instructions; check the BIOS's own interrupt code), cache and prefetch effects on self-modifying or patched code, A20 and BIOS differences, PS/2 style keyboard and mouse controllers, IDE hard disks (INT 13h limits above 504 MB: CHS translation, 1024-cylinder limit, our DPB sizes), and VGA text/graphics hardware (links to ticket 18). Produce a short report: what runs unchanged, what needed fixing, and the point past which the OS needs real changes (for example memory above 1 MB, disks above the DPB limits of 65535 blocks of 16 KB, protected-mode or paging features) or is not worth taking further.

**Blocked by:** 22

**Status:** needs-triage

**Priority:** low

- [ ] At least one 386 machine profile boots and runs the suites, or the failure is explained
- [ ] Test at the highest practical clock speed 86Box offers, with the concurrency and consoles suites in a loop to catch races
- [ ] Report: limits found (memory, speed, disk size, hardware) and a recommendation on how far to go

## Comments
- 2026-11-25: this is where higher-capacity floppies (1.2 MB, 1.44 MB, and 720K as drive A or anywhere else) get tested. On the PC1640 target drive A stays 360K 5.25" (BIOS limit) and 720K is drive B only; do not change that default. See `docs/research/dos-media-and-1.44mb.md`. Machine profiles must therefore describe each drive's type and BIOS number.
- Reference: the 86Box source is available read-only in `vendor/ref/86box` (`python tools/fetch.py --only 86box-src`); read `src/machine/` and `src/floppy/fdc.c` for what the emulated machine and controllers do before guessing. Ticket 24 covers MAME as a second emulator.
