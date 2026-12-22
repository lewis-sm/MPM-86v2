# MP/M-86 on PCE (Olivetti M24): first boot

Ticket 36. PCE (PC Emulator 0.2.2, by Hampa Hug) is a second emulator for the Olivetti M24 next to 86Box. The user supplied a build already configured for the M24 in `vendor/pce-0.2.2-xt-m24` (git-ignored, GPL, not redistributed). Written 2026-12-16 after the first boot.

## Result so far

- **The M24 floppy image boots to `0A>`** under PCE with no change to the image or the XIOS. The screen shows the new sign-on line `MP/M-86 V2.0 for the IBM PC and PC XT`, the prompt and the status line (`MP/M-86  Console 0  User 0  Printer 0  Drive A:`).
- `DIR` lists MPM.SYS. The time shown by MP/M is the host's (the M24 clock chip is emulated, `rtc = 1`), and it keeps pace with the wall clock over the minute watched.
- **Two consoles work:** Alt-F2 switches to console 1 (`1A>`, its own status line, user 1).
- **The M24 hard-disk image boots to `0C>`** too (`tests/pce-m24-hd.cfg`, the `hdboot` test image built for the M24): banner, `DIR` lists MPM.SYS on C:, and the status line shows `Drive C:` once the STATUS process has refreshed it (for the first half second it shows the start-up text `MP/M-86  Console 0`).
- The unattended suites run under PCE with `python tools/test86.py --emulator pce [--hd] [--build] --suite NAME` (see "The test harness" and "Results" below).

## How to run it

`tests/pce-m24.cfg` (floppy) and `tests/pce-m24-hd.cfg` (hard disk) are ours, derived from the emulator's `pce-m24.cfg`; they differ in `boot` (0 or 128) and the `disk` block. From the project folder:

```
mkdir build\pce
vendor\pce-0.2.2-xt-m24\bin\pce-ibmpc.exe -v -c tests\pce-m24.cfg -l build\pce\pce.log -g olivetti -r
```

(use `-c tests\pce-m24-hd.cfg` for the hard disk; the image files they name are the build outputs `build/m24/mpm86-m24.img` and `build/m24hd/mpm86-m24hd-hdboot.img`, so build those first, for example `python tools/build.py --machine m24 --hd --test hdboot`). `-r` starts running at once, `-g olivetti` picks the M24's video card, `-l` writes the log. The window is an SDL window (the process is `pce-ibmpc`).

## Findings

**Our raw images are used as they are.** The config's `disk` block takes `type = "image"`, the BIOS drive number and the layout `c`, `h`, `s`; the log confirms `drive=0 type=image blocks=720 chs=40/2/9`. No conversion with `pce-img.exe` is needed. `type = "auto"` (what the supplied config uses) recognises a raw image only if it starts with a DOS boot sector, and ours has our own boot sector, so use `image` with the geometry. The hard-disk image is a flat file of 615 cylinders x 4 heads x 17 sectors x 512 bytes (41,820 blocks), and `type = "image"` with `c = 615`, `h = 4`, `s = 17` is accepted (`DISK: drive=128 type=image blocks=41820 chs=615/4/17`). The M24 profile's `hd_heads` (5) is only the head count the loader and XIOS fall back on: `setchs` asks the BIOS (INT 13h function 8) and uses its answer. **Answered 2026-12-22:** the M24 hard-disk test image was built with a fallback of 4 and with a nonsense 7 (a wrapper that sets `hd_heads` before `build.py`; not kept), and `hdfull` passed on both PCE and 86Box each time (only the date check differs on PCE, as before), so the fallback is never used and both emulators' BIOSes answer function 8. The two answers differ, and each is consistent with its own controller: PCE's controller is `c=612 h=4 s=17` (its log, from the drive-type switches `0x37`, set before and after the BIOS's init), 86Box's M24 is set to 5 heads by the BIOS. The image is a flat file and sectors stay linear (a CP/M track is one head of one cylinder, so the image offset of track N is N x 17 sectors whatever the head count), so any head count the BIOS and the controller agree on reads and writes the same bytes. It is the XIOS taking the count from the BIOS that makes the 5-head profile work on a 4-head PCE disk. One edge is untested: PCE's controller has 612 cylinders and the image 615, so the last 3 cylinders (12 tracks, about 100K) are out of its reach at 4 heads; nothing in the suites fills the disk that far. The `hdfull` suite (a PIP copy of MPM.SYS across cylinders, a directory and allocation check) will show whether reads and writes agree. The controller PCE emulates sits at 320h, IRQ 5; without a drive 0x80 the M24 BIOS test shows `Fixed Disk  Not Ready` and boots the floppy.

**No overlay.** The supplied config had `cow = "hd0.cow"` on the hard disk, so writes would not reach the image. Ours has none: **PCE writes straight into the image file**, like 86Box, so the test scripts can read the results from it afterwards. This also means a boot changes `build/m24/mpm86-m24.img` (it is a build output; rebuild it with `python tools/build_m24.py`).

**The M24 BIOS runs unchanged.** `olivetti-m24.rom` is loaded at FC000. The self-test passes (CPU, ROM, DMA, interrupts, 640K of RAM, clock), then `Primary Boot-Strap...` loads our boot sector, MPMLDR and MPM.SYS. PCE emulates the FDC and the hard-disk controller as hardware, with `patch_bios_int19 = 0`, so the ROM's own INT 13h code is what our boot sector and XIOS call, as on a real M24 and under 86Box.

**Keys.** `tools/emukey.ps1` types with Windows scancodes into the 86Box window; a copy that looks for the process `pce-ibmpc` instead worked for text, Enter (`@`) and Alt-F2 (`~2`). The first key of the first call came out as a stray `1` in front of the command once (the second call was clean); to be understood before an unattended run depends on it. The script needs a process-name parameter instead of the fixed `86Box`.

**Screens.** `tools/screenshot.ps1 -Proc pce-ibmpc` captures the PCE window. The suites judge their runs from `SCR D` dumps written to the image, so screenshots are not needed for the checks.

**Speed.** The config has `speed = 2`. The log can end with `host system too slow, skipping 1 second`, but the `timing` suite passes: 70 s of MP/M time took 70.13 s of the wall clock, so the 50 Hz tick keeps time.

## The test harness

`tools/test86.py --emulator pce` (implies `--machine m24`) does what it does for 86Box: copies the suite's image to `build/test86/test.img`, writes `build/test86/pce.cfg` (the part of `tests/pce-m24.cfg` before its disk block, plus the image as drive A: at 40 x 2 x 9, or with `--hd` as the hard disk at 615 x 4 x 17, plus a second floppy for `hddrives`), starts `pce-ibmpc.exe`, polls the copy for the suite's marker file, stops PCE and judges the files. The suites type themselves from text built into the XIOS, so no key injection is needed. Printer output (LPT1) goes to `parallel.txt` and COM1 to `serial.txt` in that folder. `MPM_PCE` names another `pce-ibmpc.exe`.

One trap: in a character driver's options (`stdio:file=...`) a colon must be doubled, so `U:/Programming/...` has to be written `U::/Programming/...`. With a single colon PCE cut the name at the drive letter and wrote everything into a file called `U` in the working directory.

**720K floppies** (`--drive-a 720`, `--drive-b 720`): the config sets the M24's switch bit (`switches1 = 0x61`) and gives the 720K image 80 cylinders.

**Serial lines only write.** This Windows build of PCE has only the `stdio` and `null` character drivers (no `tcp`, `posix` or `pty`, although `doc/char-drivers.txt` lists them: a `tcp:` driver is accepted without an error and nothing listens). So COM1 can be captured but not fed. For `timing` that is enough: the host notes when the capture file grows. `kermit` and `kermit2` need both directions and cannot run on this build; `test86.py` says so.

The last four suites were run on 2026-12-22 (M24 hard disk, images rebuilt): `hdpersist` PASS (both boots, all 11 checks, 44 s each) and `wordstar` PASS (all 5 checks, 226 s). `wsshare` and `dbase` fail under PCE exactly as they fail under 86Box on the same images, on the PC1640 as well, so they are not the emulator's: `dbase` fails with `END OF FILE FOUND UNEXPECTEDLY` and `DISK IS FULL` at `USE` (the BDOS FCB checksum, ticket 26, deferred; [dbase.md](dbase.md)), and `wsshare` fails the same four checks as before ("no ws0 dump", "no B.TXT", "no C.TXT", "no dr dump"; [olivetti-m24.md](olivetti-m24.md)).

## Results (2026-12-16, M24, status line on)

| Suite | PCE | Notes |
|---|---|---|
| concurrency, consoles, statusrow, terminal, sysgen, maxmem, consoles16, utils | pass | `utils` takes 475 s |
| parallel, serial | pass | after the path fix above |
| noprinter | one check fails | see below |
| hdboot, hdfull (hard disk) | pass, except the date check | reads and writes agree: PIP copy of MPM.SYS and the directory and allocation check pass; the date check, see below |
| timing | pass | 70.13 s for 70 s |
| hddrives (hard disk and floppy), with drive B: 360K and 720K | pass | |
| concurrency, utils with a 720K drive A: | pass | |
| kermit, kermit2 | cannot run | PCE's serial line here gives no input |

## Differences from 86Box

1. **The M24 clock chip's year.** `hdfull`'s `TOD` check shows `Mon 12/16/30` under PCE where 86Box gives the right 2026. The chip keeps the year modulo 8 and the XIOS reads a window starting at the profile's `rtc_year0` (2024). For 2026 86Box returns 2 (the year modulo 8, which is why the window starts at 2024); PCE returns 6, which is what the years since 1980 (or since 1900) give modulo 8. The two emulators disagree about the base year, and which one is faithful to a real M24 is not known from here (the ROM is the same in both; the difference is what the emulated chip returns). It matters for real hardware: if the M24 BIOS counts from 1980, `rtc_year0` should move so that years are read as 1980 + n modulo 8. To settle it: read what the M24 BIOS itself stores when it sets the date (the ROM's INT 1Ah function 5 code), or ask PCE's author's source.
2. **A serial port with no device.** `noprinter` expects printing to COM1 with nothing connected to wait (the port reads not ready, as in 86Box with no device). With `driver = "null"` PCE's port does not read not ready: PIP finishes and the prompt returns. The XIOS decides readiness from the line status/modem lines; PCE's null driver most likely raises them. Treat as an emulator difference unless a PCE option leaves the lines low (not found in `doc/char-drivers.txt`).

## Still to do

See the ticket: the hard-disk image, the harness (`test86.py` with a PCE option), the end-of-run detection (polling the image for the marker file as for 86Box, and a way to stop PCE: its monitor or killing the process), and the suites.
