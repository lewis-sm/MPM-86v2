# Olivetti M24 under 86Box (ticket 21, first pass, 2026-12-11)

`python tools/test86.py --machine m24 [--hd] --suite NAME` runs a suite on the emulated `[8086] Olivetti M24` (BIOS 1.44, 8 MHz, its own OGC video and MM58174 clock, the WD1002A controller with the BIOS hard-disk code in the M24's ROM) instead of the PC1640. The first pass used the PC1640 images, unchanged except for the head count below; `tools/build_m24.py` and the machine profile ([../machines.md](../machines.md)) now build the M24's own. `tools/fetch.py` fetches the three ROM files (not required by the normal build).

## Results
| Suite | M24 |
|---|---|
| concurrency, consoles, terminal, sysgen, parallel (floppy) | pass; `SCR S` sleeps its 15 s of wall-clock time, so the 50 Hz tick is right at 8 MHz |
| hdfull, hddrives (hard disk) | pass, date included (below) |
| hdboot | the same failed check as on the PC1640 (its DIR expectation is out of date); the M24 boots and runs the commands |

Not run on the M24 yet: utils, kermit, consoles16, wordstar and the applications.

## What had to change or be known
- **The M24 screen was blank** because 86Box needs a font ROM for the OGC card (`roms/video/ogc/`); the system itself was running (tests passed with an empty-looking window). With the font, the BIOS banner, our loader and the consoles show.
- **Hard-disk heads.** The M24's BIOS sets the 86Box controller to 5 heads per cylinder; the PC1640's to 4. The loader and XIOS took 4 from the build, so cylinder 1 (the directory) was read from the wrong sectors: "The File MPM.SYS Not Found On This Disk" (found by copying the directory to LBA 17*N for N heads, and watching the loader find it at N = 5). `setchs` in `xios/LDBIOS.A86` and `xios/XIOS.A86` now asks the BIOS once per hard disk (INT 13h function 8, DH = last head) and keeps the build's number if the BIOS will not say. The image layout is unchanged: sectors stay linear (the controller maps cylinder, head and sector with the same head count).
- **The date.** On the M24 `TOD` showed 09/25/81: INT 1Ah function 4 gives no usable date (the MM58174 keeps no year; the M24 BIOS counts leap years in a status register). The XIOS now reads the chip directly (`rtcread`) and takes the year modulo 8 from a window starting at the profile's `rtc_year0`; see [../machines.md](../machines.md). `hdfull` passes with the date check on both machines.

## Still to do for the ticket
The applications on the M24, and the M24's 640x400 text modes if wanted. 86Box's M24 floppy defaults are 360K drives like the PC1640's; 720K and 1.2 MB drive types are untested.
