# First boot on the PC1640 (86Box), 2026-11-23

`python tools/build_stock.py` then `python tools/build_pc1640.py [--kernel 20|21]` produces `build/pc1640/mpm86-pc1640.img` (360K pure CP/M-86 floppy), which boots in 86Box (`[8086] Amstrad PC1640`, ROMs from the 86Box roms repo fetched to `vendor/86box-roms`, config `build/86box/86box.cfg`) to the MP/M-86 prompt `0A>` and runs DIR (loaded from disk as a transient process).

## Evidence
- Boot chain: PC1640 BIOS -> `xios/BOOT.A86` (one sector, 0000:7C00) -> MPMLDR (17 sectors, tracks 0-1, loaded at 0400:0000) -> `MPM.SYS` (code 1008, data 153F) -> our XIOS init banner -> TMP `0A>`.
- `--kernel 20` (rebuilt DRI 2.0 modules): prompt, `dir` works. 2.1 utilities (`mpmstat`, `stat`) fail or hang against it ("Not Enough Memory" / no output): version mismatch, not investigated.
- `--kernel 21` (prebuilt MP/M-86 2.1 modules, same XIOS): prompt, `mpmstat` works and shows Ready/Flag Waiting/Queue lists with the Tick flag, so the scheduler and the 50 Hz tick work.

## What was needed beyond the plan (lessons)
- Underscores are ignored in A86 symbols (`rd_err` collides with `rderr`).
- CP/M tool inputs need CRLF line endings (GENDEF errors with "extra ?" otherwise).
- GENDEF's `dks` is the number of blocks, not Kbytes.
- Without a translate table the 2.0 BDOS passes 0-based record numbers to SETSEC.
- The BIOS (INT 13h) needs a much bigger stack than LDMPM provides: the loader and the XIOS switch to a private stack for every BIOS call. In the XIOS, INT 13h also sets `nodisp` so the tick handler does not dispatch (the BIOS gate); INT 10h/16h run with interrupts off.
- GENSYS 2.0 defaults the system drive to B:; pass `--sysdrive A`.
- Keep the BIOS interrupt vectors: the stock XIOS's "trap all vectors" init is dropped. Tick = INT 08h at 50 Hz (PIT 5D38h); the BIOS INT 08h is chained every 3rd tick.
- The 86Box window crops the picture to about 53x16 text cells in this setup, so the XIOS clears the screen at init and the debug heartbeat (`heartbeat equ true`) draws at row 0, columns 40-47.
- Keystrokes must be injected as hardware scancodes (`tools/emukey.ps1`; PowerShell `SendKeys` does not reach 86Box). `tools/screenshot.ps1` captures only the 86Box window with PrintWindow. Never capture the desktop.

## Open
- Hard-disk image and boot (WD1002A controller in 86Box, partition table entry): not started.
- Second concurrent user process on the single console, then script the whole thing (86Box run + keystroke test) for the "Done" definition.
- 2.0 kernel with 2.0 utilities: no 2.0 binaries of DIR/STAT etc. exist in the archive (PL/M sources only); needs PLM86 or use 2.1 utilities with the 2.1 kernel.
- Real-hardware risk: BIOS keyboard IRQ handler runs on whatever stack is current (UDA stacks are small).

## Concurrency proof (2026-11-24)
- `tests/CTEST.A86` (built into the floppy as CTEST.CMD): `ctest a` and `ctest b` each call GETDEFCON (153) and C_DETACH (147) so TMP returns to the prompt, print their start time, DELAY 6 s / 2 s, print their finish time, terminate. Reports are direct writes to video rows 1 and 3 (console I/O would block on ownership). Needs the CLOCK RSP for time of day.
- Result: A 12:00:56 -> 12:01:02, B 12:00:58 -> 12:01:00 (B started later and finished first), so both ran at once. Without the detach the second command waits for the first.
- A program's second P_CLI call failed with code 0x20 (cause unknown); it is not needed for the test.
- XIOS console output treats form feed (0Ch) as clear screen.
- `tools/emukey.ps1` now refuses to type unless 86Box is the foreground window (an earlier version typed into the wrong window).
