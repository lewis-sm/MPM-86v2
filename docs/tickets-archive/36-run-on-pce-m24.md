# 36: Run and test the Olivetti M24 images under PCE as well as 86Box

**What to build:** Boot our M24 floppy and hard-disk images under PCE (PC Emulator 0.2.2, built for the Olivetti M24) and run the same unattended suites we run under 86Box, so the M24 build is checked by a second, independently written emulator. A difference between the two is either a bug in our XIOS that one emulator hides, or an emulator quirk; each one found gets a recorded cause. This is the M24 counterpart of ticket 24 (MAME, PC1640 and later).

The user has put a ready-made PCE for the M24 in `vendor/pce-0.2.2-xt-m24` (git-ignored, like the rest of `vendor/`; it is not in `tools/vendor.json` yet).

**What the folder holds (read on 2026-12-16):**
- `bin/pce-ibmpc.exe` (with `pce-img.exe`, `pfdc.exe`, `pbit.exe`, `SDL.dll`). `run-olivetti.bat` starts it: `bin\pce-ibmpc.exe -v -c pce-m24.cfg -l pce.log -g olivetti -r`. There are also `run-cga.bat`, `run-ega.bat` for other video cards.
- `pce-m24.cfg`: `model = "m24"`, `boot = 128` (hard disk first; a floppy boots with 0), 640K of RAM, the BIOS `rom/olivetti-m24.rom` at FC000, 8086 with `speed = 2` (what that multiplier means in PCE is to be found out), two floppy drives, DIP switches `switches0 = 0x00`, `switches1 = 0x60` (compare with what the M24 ROM reads: ticket 34 found the 720K switch at port 67h), video `olivetti`.
- Disks, in the order PCE tries the files: `fd0.pfdc` / `fd0.img`, `fd1...`, and for drive 0x80 `hd0.pimg` / `hd0.qed` / `hd0.img` with `cow = "hd0.cow"`. A copy-on-write overlay means **writes go to `hd0.cow` and the base image is not changed**, so a test that reads its results from the disk image afterwards (`tools/test86.py` does) has to read through the overlay or leave the `cow` line out. The example config has the `cow` line commented out and `readonly = 0`, so a raw image with no overlay is written directly and `test86.py` can read it afterwards as it does for 86Box. The example's floppy controller section says drives not assigned to a PCE drive are handled by PCE's own INT 13 handler, and `accurate`/`ignore_eot` options exist: check what the M24 config does, since our boot sector and XIOS use INT 13h. The `hd0.pimg` present is 21,307,904 bytes (PCE's own format; its geometry has to be compared with our M24 profile: 5 heads, `tools/machines.py`, `docs/research/olivetti-m24.md`).
- `images/disk1-4.img` are AT&T MS-DOS 3.30A disks. They are third-party and stay out of the repository (the folder is git-ignored).
- `ser1.out`, `ser2.out`, `par1.out`, `par2.out`: PCE writes serial and parallel output to files, which could serve the serial and printer suites.
- PCE is GPL-licensed (`doc/COPYING`). It is not redistributed by the repository; a `tools/vendor.json` entry only if the licence and the folder's origin allow it.

**Questions to answer first (a short note in `docs/research/pce-m24.md`):**
1. How do our images load? The user pointed out that the example config (`vendor/pce-0.2.2-xt-m24/pce-ibmpc-examplecfg.txt`, from line 594) lets PCE use **our raw `.img` files as they are**: a `disk` block with `type = "image"`, the drive number (0 and 1 floppies, 128 and 129 hard disks), `file`, `offset` and the layout `c`, `h`, `s` (and `visible_c/h/s` for the size the BIOS reports). So no conversion with `pce-img.exe` is needed. Our floppy is 40 cylinders, 2 heads, 9 sectors of 512 bytes (360K); the M24 hard disk is 615 cylinders, 5 heads, 17 sectors (check against `tools/machines.py`). `type = "auto"` detects a raw image only if it starts with a DOS boot sector, and ours has our own CP/M-86 boot sector, so "auto" will probably not work and "image" with explicit geometry is the way. Still to check: that PCE's M24 emulation presents the same disk (heads, sectors) that the M24 ROM's INT 13h and our XIOS expect.
2. How are keystrokes fed in unattended? `tools/test86.py` types into the 86Box window (`tools/emukey.ps1`); PCE has an SDL window too, and a monitor (`doc/monitor.txt`) and messages (`doc/messages.txt`) that may take key events or `emu.exit` from a script. Pick the method that works without a visible window if possible.
3. How is the end of a run detected and the result read? `test86.py` polls a copy of the image for the suite's marker file (for example `DONE.TXT`) and then judges the files on the disk. With the `cow` overlay that needs a merge step or no overlay.
4. Timing: PCE's `speed` setting and the timer: does the 50 Hz tick match wall-clock time (the `timing` suite compares the tick with the host clock)? A fast or slow emulated CPU also changes how long the suites need.
5. The M24 BIOS date: the XIOS reads the clock chip itself (ticket 21); does PCE emulate the MM58174 chip (`rtc = 1` is set)?

**Blocked by:** 21 (M24 profiles, done). Nothing else.

**Status:** done (2026-12-17), except the open boxes below: `kermit`/`kermit2`, four suites not yet tried, and the head-count question

**Priority:** low (the M24 suites already pass under 86Box; this adds confidence and may find bugs that 86Box hides)

- [x] `docs/research/pce-m24.md`: how our floppy and HD images boot under PCE (command line, config, image conversion), and the answers to the questions above (2026-12-16 and 2026-12-17: floppy, HD, speed, 720K, serial lines)
- [x] A PCE config of ours (`tests/pce-m24.cfg`, taking the ROM and the emulator from `vendor/`) that uses our raw images with `type = "image"` and their geometry, and no `cow` overlay (floppy only so far)
- [x] The floppy image (`build/m24/mpm86-m24.img`) boots to `0A>` under PCE (2026-12-16: banner, status line, `DIR`, Alt-F2 to console 1 all work)
- [x] The hard-disk image boots to `0C>` under PCE (2026-12-16: `tests/pce-m24-hd.cfg`, the `hdboot` test image; `DIR` works, status line shows `Drive C:`). Open: why the 5-head mapping works with PCE's 4-head disk (see the note), and whether writes agree (`hdfull`)
- [x] `tools/test86.py --emulator pce` runs a suite under PCE and judges it from the image, with the same checks as for 86Box (floppy and hard disk, 360K and 720K)
- [x] `concurrency`, `consoles` and `statusrow` pass under PCE on the M24 floppy; `hdfull` passes on the M24 hard disk except the date check (2026-12-16; see the note)
- [x] The other M24 suites pass, or each difference from 86Box has a recorded cause. 2026-12-16: `utils`, `terminal`, `sysgen`, `maxmem`, `serial`, `parallel`, `consoles16`, `hdboot`, `timing`, `hddrives` (B: 360K and 720K) and 720K drive A: (`concurrency`, `utils`) pass. Recorded differences: the M24 clock chip's year (`hdfull` shows 2030), a serial port with no device (`noprinter`), and `kermit`/`kermit2` cannot run (this PCE build has no serial input). Not tried: `wordstar`, `wsshare`, `dbase`, `hdpersist`
- [x] `docs/machines.md` names PCE as a second emulator for the M24; `docs/research/olivetti-m24.md` and `README.md` (testing section) updated
- [ ] `kermit` and `kermit2` under PCE: the Windows build here has only the `stdio` and `null` serial drivers, so a PCE build with a working input driver (`tcp`, `posix` or `pty`) is needed
- [ ] `wordstar`, `wsshare`, `dbase` and `hdpersist` under PCE: not tried (the first three need the owner's applications)
- [ ] Why the M24's 5-head mapping works with PCE's 4-head disk (the HD box above records the question; `hdfull` passes, so reads and writes agree)
- [x] Licence note: PCE (GPL) is not redistributed and has no download source in the repo, so `NOTICE.md` and `tools/vendor.json` are unchanged; `docs/research/pce-m24.md` says so
