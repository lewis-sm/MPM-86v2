# Machine profiles

The build targets more than one machine. A **machine profile** (`tools/machines.py`) holds what differs between them, so each machine has its own build folders, images, settings files and manifest, and the PC1640 stays the default.

| | `pc1640` (default) | `m24` |
|---|---|---|
| Machine | Amstrad PC1640 | Olivetti M24 (notes: [research/olivetti-m24.md](research/olivetti-m24.md)) |
| Build script | `tools/build.py` (`--machine pc1640` is the default) | `tools/build_m24.py` (same as `build.py --machine m24`) |
| Floppy image | `build/pc1640/mpm86-pc1640.img` | `build/m24/mpm86-m24.img` |
| Hard-disk image | `build/pchd/mpm86-pchd.img` | `build/m24hd/mpm86-m24hd.img` |
| System settings ([sysgen.md](sysgen.md)) | `sysgen-floppy.ini`, `sysgen-hd.ini` | `sysgen-m24-floppy.ini`, `sysgen-m24-hd.ini` |
| Default manifest ([image-manifest.md](image-manifest.md)) | `images/pc1640hd-default.json` | `images/m24hd-default.json` |
| Hard-disk heads the build starts from | 4 | 5 (the XIOS and loader also ask the BIOS) |
| Date and time at boot | BIOS INT 1Ah | the MM58174 clock chip, read directly (below) |
| 86Box machine, CPU clock | `pc1640`, 7.16 MHz | `m24`, 8 MHz |

```
python tools/build_m24.py                                       floppy
python tools/build_m24.py --hd --freshbuild images/m24hd-default.json
python tools/test86.py --machine m24 [--hd] --suite NAME --build
```

To start an image by hand in 86Box, use the config `rebuild.py` writes (an existing one is left alone; delete it to have it rewritten):

| | floppy | hard disk |
|---|---|---|
| PC1640 | `86Box.exe -P build/86box -R vendor/86box-roms` | `... -P build/86box-hd ...` |
| M24 | `... -P build/86box-m24 ...` | `... -P build/86box-m24-hd ...` |

`test86.py --machine NAME` builds with that machine's profile and runs it on that 86Box machine. The two manifests start as copies; edit each for its machine. Each machine keeps its own settings files and user files, so a build for one never touches the other's disk.

## A 720K drive B:
`build.py --drive-b 720` (and `test86.py --drive-b 720 --suite hddrives`) builds for a 3.5 inch 720K drive B:: the XIOS gives B: its own disk definition (80 x 2 x 9, 355 blocks of 2K, 256 directory entries; the same as `cpmdisk.py --format 720`), and the build goes to `build/<machine>-b720` so the standard images are untouched. Drive A: stays a 360K disk. A 360K disk in such a drive B: is not readable. The `hddrives` suite passes on both machines, including a 400K file read and a write past it. **M24:** its BIOS has one switch for "3.5 inch 720K drives" (both drives), and with it set double-steps every drive, to read 40-track disks. Bit 7 of the head number in an INT 13h call cancels that, so the XIOS sets it for drive B: (`bios_720_head_bit` in the profile, `dhbit` in `drives.lib`); `test86.py` makes both 86Box drives 720K for that reason. Drive A: still boots our 360K disk, which the BIOS double-steps correctly. Found by reading the BIOS ROM (INT 13h entry at F000:EC59, switch test at FE805, seek at FEEF2). Disk errors now show the BIOS status code.

## A 720K drive A: (M24, 286 AT)
`build_m24.py --drive-a 720` (and `test86.py --machine m24 --drive-a 720 --suite NAME`) builds a floppy image of 720K that boots from a 3.5 inch 720K drive A: (`build/m24-a720/mpm86-m24.img`, 355 blocks, 256 directory entries). Drive B: is then a 720K drive too, with the same disk definition (the M24 has one switch for both drives). The boot sector and loader are unchanged; the loader (`LDBIOS.A86`, `ldrives.lib`) and the XIOS set bit 7 of the head number as described above. `concurrency` and `utils` pass. The 286 AT (`--machine at286 --drive-a 720`) takes the same image: its BIOS needs neither the head bit nor a shared switch, so only drive A: is 720K, and `concurrency` and `utils` pass. Not for the PC1640, whose BIOS makes drive A: 360K (the build refuses it), and not for the hard-disk build.

## 1.2 MB and 1.44 MB floppies (286 AT)
`build.py --machine at286 --drive-a 1440` (or `1200`) builds a floppy image of 1,474,560 (1,228,800) bytes that boots from a 3.5 inch 1.44 MB (5.25 inch 1.2 MB) drive A:, in `build/at286-a1440` (`-a1200`; the M24's 720K drive A: is `build/m24-a720`); `--drive-b 1440` or `1200` makes B: such a drive (the hard-disk build with a data floppy). The disk is made from its format in `tools/cpmdisk.py`: 80 cylinders, 2 heads, 18 (15) sectors, 4K blocks, 256 directory entries, two reserved tracks. The build writes B:'s or A:'s `diskdef` line from the format (`floppy_def` in `tools/build.py`), and the boot sector's sectors per track (`spt1`) from it; the boot sector, loader and XIOS code are unchanged, because the XIOS takes the sectors per track from the disk definition. With `--drive-a` drive B: is the same kind of drive. `test86.py --machine at286 --drive-a 1440 --suite NAME` makes the 86Box drive and the CMOS match. `concurrency` and `utils` pass for both sizes as drive A:, and `hddrives` for both as drive B: (a 400K file read, a file written past it). **Other machines:** the PC1640 takes only 360K in drive A: (and 720K in B:), the build refuses the rest. The M24's BIOS supports only 360K 5.25 inch and up to 720K 3.5 inch drives, two at most (even v1.44: [Retrospace](https://www.retrospace.net/infoseiten/readm.php?id=125)); it does not boot a 1.44 MB disk (it stops at "Primary Boot-Strap" after its diagnostics) and stops at "Fixed Disk" with a 1.2 MB drive (ticket 34), so its `--drive-a` takes 360 and 720 only; a 360K disk does boot there with a 1.44 MB drive.

## The M24 date
The M24 BIOS's INT 1Ah gives no usable date (it showed 09/25/81), so on the M24 the XIOS reads the clock chip itself (`rtcread` in `xios/XIOS.A86`, ports 70h to 7Fh; the build sets `rtcyear` in `sysgen.lib` from `rtc_year0` in the profile). The chip keeps month, day and time but **no year**: the M24 counts years from a leap year in the low three bits of register 0Fh, so the year is known only modulo 8. The XIOS takes the year in the 8 years starting at `rtc_year0` (2024 to 2031). From 2032 set `rtc_year0` later in `tools/machines.py` and rebuild, or `TOD` shows a year 8 too early. The chip model is 86Box's (`src/machine/m_xt_olivetti.c`); real M24 hardware is untested, so treat the year rule as unconfirmed there.

`test86.py --machine m24 --hd --suite hdfull --date YYYY-MM-DD` starts the chip at noon on that date instead of the host's (it writes `nvr/m24.nvr` in the test folder and sets `time_sync = disabled` for 86Box) and checks that `TOD` shows it, for example `--date 2024-02-29`. M24 and 86Box only.

## Adding a machine
Add an entry to `PROFILES` in `tools/machines.py` (folders and tags, settings and manifest files, head count, clock source `rtc_year0`, 86Box machine, clock, hard-disk controller, and for an AT its video card, keyboard, memory and CMOS) and, if you want a short command, a script like `tools/build_m24.py`. Differences the build cannot know in advance (the BIOS's head count, for one) are found by the XIOS at run time, which is why the XIOS source has no per-machine switches yet.

## 386-class machines (`at386sx`, `at386dx`)

`--machine at386sx` (86Box `awardsx`, i386SX at 25 MHz, Award BIOS v4.20, 2 MB) and `--machine at386dx` (`award495`, i386DX at 40 MHz, Award BIOS, 4 MB) run the same images as the PC1640 and the 286 with the same options (`test86.py --machine at386dx [--hd] --suite NAME --build`; the build folders are `build/at386sx`, `build/at386dx` and their `hd` versions). Every suite passes on both, floppy and hard disk, with no change to the OS; results, limits and what was not tried are in [research/386.md](research/386.md) (issue #23). The profile keys `cpu` (the 86Box CPU family) and `cmos_ext` (extended memory in the CMOS, counted from 1 MB on these BIOSes) are what differ from the 286 profile. The BIOS ROMs are optional downloads (`python tools/fetch.py --only at386sx-rom-award`, `--only at386dx-rom-award`).

## An AT-class 286 (`at286`)

`--machine at286` runs the PC1640 images, unchanged, on an 86Box 286 AT (Award BIOS, 8 MHz, EGA card, AT keyboard, AT IDE hard disk). It is a test machine, not a build target: the profile reuses the PC1640's settings files, but has its own build folders and images (`build/at286/mpm86-at286.img`, `build/at286hd/mpm86-at286hd.img`, so building one machine never overwrites the other's) and its own manifest, `images/at286hd-default.json`. The images are the same bytes as the PC1640's apart from what the manifest adds. To move your own files from a PC1640 hard disk to the AT's, copy the image file to `build/at286hd/mpm86-at286hd.img` before the next `--hd` build; the build keeps the files you added (docs/NEXT.md, "Your disks"). `test86.py` writes the CMOS the BIOS needs (`nvr/award286.nvr`) for each run, from the drive types, memory and video card in the profile. `--fdd 525_2hd` or `--fdd 35_2hd` makes drive A: a 1.2 MB or 1.44 MB drive.

```
python tools/fetch.py                      downloads the Award BIOS and EGA ROMs into vendor/ (git-ignored)
python tools/test86.py --machine at286 [--hd] --suite NAME --build
```

To use the AT yourself, build the image (for the file list in `images/at286hd-default.json`: `python tools/build.py --machine at286 --hd --freshbuild`; `--freshbuild FILE` takes another manifest), then

```
python tools/test86.py --machine at286 --hd --run
```

`--run` writes the 86Box configuration and CMOS into `build/run-at286hd` (`build/run-at286` without `--hd`; `run-pchd` and `run-pc1640` for the PC1640), attaches `build/at286hd/mpm86-at286hd.img` itself, not a copy, so what you do on the disk stays, and returns when you close 86Box. `--image PATH` names another image. It works for the other machines too (`--machine m24`, `--emulator pce`).

Boot takes about 100 s from floppy (50 s from the hard disk) on this machine; the suites pass, apart from what [research/at286.md](research/at286.md) lists as untested. Use an EGA or VGA card: a CGA card has four text pages and the XIOS uses eight.

**Real key presses (`realkeys`, `realkeys16`; ticket 38).** The other suites type through the XIOS. These two press keys in 86Box's window as Windows input events (`tests/keys_host.py`), so the emulated keyboard controller and the BIOS keyboard handler run for real: `realkeys` types letters, digits, shifted symbols and backspaces, switches console 0 and 1 with Alt-F2 and Alt-F1, cancels a line with ^X and presses up, left, F1, home, delete and up for VTTEST; `realkeys16` shows each of 16 consoles with its own key (Alt-F1 to Alt-F10, Alt-1 to Alt-6) and dumps its screen. `python tools/test86.py --machine at286 --build --suite realkeys` (about 3 minutes; `realkeys16` about 6). Windows delivers key events only to the window in front, so the suite brings 86Box to the front and **you must leave the keyboard and mouse alone while it runs**: every key checks that 86Box is still in front and waits for it (up to 60 s) rather than typing into another window. 86Box only, not part of `rebuild.py --full`. Both pass on the AT (all 16 consoles, the grey cursor keys and F1). `realkeys` passes on the M24 as well (2026-12-23): the test translates its typed characters to the M24's own keyboard layout, and the M24 profile's `edit_keys` gives Insert, Home, Delete and End their M24 scan codes in the XIOS (they did nothing there before; Page Up and Page Down still do not work on the M24). Measured with the `keydump` suite; `docs/research/olivetti-m24.md`. `realkeys16` passes on the M24 too (2026-12-23, all 16 consoles with Alt-F1 to Alt-F10 and Alt-1 to Alt-6): the console-switch keys use the same codes there as on the PC.

## Status line

Both machines paint the status line (ticket 35) into row 25 of each console's text page, in the same way: the XIOS writes to the page segment of each console, which is the MDA/CGA page of the machine's BIOS mode. The `statusrow` suite passes on both floppy images and on the PC1640 hard-disk image, and `statusrow16` (10 consoles, some in RAM while hidden) on the PC1640. A cursor or scroll that reaches row 24 stops there, so the line is not scrolled away.

## MAME (second emulator for the PC1640)

`tools/test86.py --emulator mame [--hd] --suite NAME` runs the PC1640 images in MAME (0.271 and 0.289, its `pc1640` driver) instead of 86Box; `--machine pc1640` is implied. `--machine m24` runs the M24 floppy images on MAME's `m24` driver, which MAME marks preliminary: for information only (`tests/mame_m24.lua` answers the BIOS's "Select Alternate CPU" question). MAME is not part of the repository, and neither are its ROM sets: set `MPM_MAME` to `mame.exe` (or put it on the PATH or in `vendor/mame`); `pc1640.zip`, `pc1640_iga.zip` and, for the hard disk, `isa_hdc.zip` must be in the `roms` folder beside it. The hard-disk image is converted to a CHD with `chdman` for the run and read back afterwards, and the run lasts the suite's timeout in emulated time (MAME runs about six times faster than the clock), so an HD suite shows its result only at the end. The `timing` and `kermit` suites run on COM1 through a TCP connection (MAME's null modem connects to the test); `serial`, `parallel`, `kermit2` (the driver has one serial port) and the real-key suites cannot run there. The setup, the results and the differences from 86Box (a blank NVRAM starts the clock at 1980, which `tests/mame_clock.lua` corrects; the printer port reads as always busy) are in [research/mame.md](research/mame.md).

## PCE (second emulator for the M24)

`tools/test86.py --emulator pce [--hd] --suite NAME` runs the M24 images in PCE (PC Emulator 0.2.2, configured as an Olivetti M24) instead of 86Box; `--machine m24` is implied. Kermit cannot run there (this PCE build's serial lines give no input). PCE is not part of the repository: put it in `vendor/pce-0.2.2-xt-m24` or set `MPM_PCE`. `tests/pce-m24.cfg` and `tests/pce-m24-hd.cfg` start it by hand. How it is set up, the results and the differences from 86Box (the clock chip's base year, a serial port with no device) are in [research/pce-m24.md](research/pce-m24.md).
