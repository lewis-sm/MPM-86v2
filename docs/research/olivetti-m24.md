# Olivetti M24 under 86Box (ticket 21, 2026-12-11 to 2026-12-14)

`python tools/test86.py --machine m24 [--hd] --suite NAME` runs a suite on the emulated `[8086] Olivetti M24` (BIOS 1.44, 8 MHz, its own OGC video and MM58174 clock, the WD1002A controller with the BIOS hard-disk code in the M24's ROM) instead of the PC1640. The first pass used the PC1640 images, unchanged except for the head count below; `tools/build_m24.py` and the machine profile ([../machines.md](../machines.md)) now build the M24's own. `tools/fetch.py` fetches the three ROM files (not required by the normal build).

## Results
| Suite | M24 |
|---|---|
| concurrency, consoles, consoles16, terminal, sysgen, parallel, serial, noprinter, utils (floppy) | pass |
| kermit, kermit2 (Kermit on COM1 and COM2, retry timing) | pass |
| hdboot, hdfull, hddrives, hdpersist (hard disk) | pass, date included (below) |
| wordstar | pass |
| maxmem, timing | pass (see the timing section) |
| wsshare, dbase | fail, **the same way on the PC1640**, so not the M24. dbase is ticket 26 (the BDOS FCB checksum). wsshare (two WordStar consoles sharing the disk) fails four checks, "no ws0 dump", "no B.TXT", "no C.TXT", "no dr dump"; it was not investigated. |

`hdboot` had an out-of-date check on both machines (it expected TYPE and SCR in the DIR listing, but the programs have the system attribute, which DIR does not list); it now expects MPM.SYS.

## Timing
`python tools/test86.py [--machine m24] --suite timing` runs `tests/TIMING.A86`, which sends a byte on COM1 every 500 ticks (10 s at 50 a second) with MP/M's delay call, 8 bytes in all, while the host notes the wall-clock time each byte arrives (`tests/timing_host.py`, through 86Box's serial pipe). Over 70 s of MP/M time the host measured **70.12 s on the M24 (8 MHz) and 70.13 s on the PC1640 (7.16 MHz)**, every gap within 5% of 10 s. The tick comes from the timer chip, not from the CPU clock, so the faster CPU made no difference, and the CLOCK RSP and `TOD` keep the right pace. Both runs are of 86Box, which sets the emulated pace; a real machine has not been tried.

## What had to change or be known
- **The M24 screen was blank** because 86Box needs a font ROM for the OGC card (`roms/video/ogc/`); the system itself was running (tests passed with an empty-looking window). With the font, the BIOS banner, our loader and the consoles show.
- **Hard-disk heads.** The M24's BIOS sets the 86Box controller to 5 heads per cylinder; the PC1640's to 4. The loader and XIOS took 4 from the build, so cylinder 1 (the directory) was read from the wrong sectors: "The File MPM.SYS Not Found On This Disk" (found by copying the directory to LBA 17*N for N heads, and watching the loader find it at N = 5). `setchs` in `xios/LDBIOS.A86` and `xios/XIOS.A86` now asks the BIOS once per hard disk (INT 13h function 8, DH = last head) and keeps the build's number if the BIOS will not say. The image layout is unchanged: sectors stay linear (the controller maps cylinder, head and sector with the same head count).
- **The date.** On the M24 `TOD` showed 09/25/81: INT 1Ah function 4 gives no usable date (the MM58174 keeps no year; the M24 BIOS counts leap years in a status register). The XIOS now reads the chip directly (`rtcread`) and takes the year modulo 8 from a window starting at the profile's `rtc_year0`; see [../machines.md](../machines.md). `hdfull` passes with the date check on both machines.

## PCE
The M24 images also run in PCE, a second emulator: `docs/research/pce-m24.md` (ticket 36).

## The M24 keyboard (2026-12-23)

What the BIOS hands a program for each key pressed in 86Box's window, measured with `tests/KEYDUMP.A86` (the `keydump` suite: `python tools/test86.py [--machine m24] --suite keydump --build`; it reads INT 16h's words, AL = ASCII, AH = scan code, while `tests/keys_host.py` presses the keys as Windows scan codes). Which machine it is changes the answer, because 86Box does not send the PC's codes to the M24: it remaps each key to the M24 "deluxe" keyboard's codes (`scancode_olivetti_m24_deluxe`, `vendor/ref/86box/src/machine/m_xt_olivetti.c`, the comment before the table), and the M24 ROM then turns them into characters with **its own national layout table**.

**Symbols.** Letters, digits and the unshifted `-`, `;`, `,`, `.`, `/`, `\`, `<`, `>`, `?` and `|` are the same; many symbols are not (US key position on the left; for the PC1640 the ASCII is what the key says):

| Key pressed (US position) | PC1640 BIOS | M24 BIOS |
| --- | --- | --- |
| `a` | `a` (scan 1E) | `a` |
| `Z` | `Z` (scan 2C) | `Z` |
| `1` | `1` (scan 02) | `1` |
| `!` | `!` (scan 02) | `!` |
| `@` | `@` (scan 03) | `"` **differs** |
| `#` | `#` (scan 04) | `#` |
| `$` | `$` (scan 05) | `$` |
| `%` | `%` (scan 06) | `%` |
| `^` | `^` (scan 07) | `&` **differs** |
| `&` | `&` (scan 08) | `'` **differs** |
| `*` | `*` (scan 09) | `(` **differs** |
| `(` | `(` (scan 0A) | `)` **differs** |
| `)` | `)` (scan 0B) | `_` **differs** |
| `-` | `-` (scan 0C) | `-` |
| `=` | `=` (scan 0D) | `^` **differs** |
| `[` | `[` (scan 1A) | `@` **differs** |
| `]` | `]` (scan 1B) | `[` **differs** |
| `;` | `;` (scan 27) | `;` |
| `'` | `'` (scan 28) | `:` **differs** |
| `,` | `,` (scan 33) | `,` |
| `.` | `.` (scan 34) | `.` |
| `/` | `/` (scan 35) | `/` |
| ``` | ``` (scan 29) | `]` **differs** |
| `\` | `\` (scan 2B) | `\` |
| `_` | `_` (scan 0C) | `=` **differs** |
| `+` | `+` (scan 0D) | `~` **differs** |
| `{` | `{` (scan 1A) | ``` **differs** |
| `}` | `}` (scan 1B) | `{` **differs** |
| `:` | `:` (scan 27) | `+` **differs** |
| `"` | `"` (scan 28) | `*` **differs** |
| `<` | `<` (scan 33) | `<` |
| `>` | `>` (scan 34) | `>` |
| `?` | `?` (scan 35) | `?` |
| `~` | `~` (scan 29) | `}` **differs** |
| `|` | `|` (scan 2B) | `|` |

So `realkeys` typed `!@#$%^&*()` and the M24 screen showed `!"#$%&'(`: it is the M24 layout, not lost keys. To make the M24 print a wanted character, press the key whose M24 column shows it (for example `@` is the unshifted `[` key).

**Cursor and function keys** (all ASCII 00, scan code in the table; the PC1640 is the plain PC set):

| Key | PC1640 | M24 |
| --- | --- | --- |
| F1 to F10 | 3B to 44 | 3B to 44 (same) |
| F11, F12 | no word (the 83-key BIOS ignores them) | 54, 55 |
| Up, Down, Left, Right | 48, 50, 4B, 4D | 48, 50, 4B, 4D (same) |
| Home, End | 47, 4F | 57, 59 (the M24's F14 and F16) |
| Insert, Delete | 52, 53 | 56, 58 (F13 and F15) |
| Page Up, Page Down | 49, 51 | 0000 (the M24's CLEAR and BREAK keys give an empty word) |

86Box's remap lists Insert, Home, Delete and End as F13 to F16 (the M24's keys in those positions) and Page Up and Page Down as CLEAR and BREAK. The consequences for this project:

- The XIOS maps Home, End, Insert, Delete, Page Up and Page Down by the PC scan codes (`xios/CONDATA.A86`, `curstab` and `vtkeys`), so before 2026-12-23 **only the arrows and F1 to F10 worked** on the M24; the other editing keys did nothing in H19 and in VT100 mode. The arrows work because the M24 uses the PC codes for them. **Fixed 2026-12-23:** the M24 profile has `edit_keys` (`tools/machines.py`: Insert 56h, Home 57h, Delete 58h, End 59h), and `build.py` adds those rows to the key tables in its copy of `CONDATA.A86` (the places marked `;@EDKEYH@` and `;@EDKEYV@`). The other machines get no extra rows. Page Up and Page Down still do nothing on the M24: the BIOS gives the same empty word for both.
- Alt-F1 to Alt-F10 (console switching) work: the `realkeys` checks for them pass on the M24.
- `realkeys` (the attended suite) passes on the M24 since 2026-12-23: `keys_for_machine` in `tools/test86.py` turns each typed character into the key that gives it on the M24 (`M24_LAYOUT`, the table above), and Home and Delete work with the mapping.

Whether a real M24 keyboard produces these codes is not known: the table is 86Box's model.

## Still to do for the ticket
The M24's 640x400 text modes if wanted. 86Box's M24 floppy defaults are 360K drives like the PC1640's; other drive types were tried with `test86.py --machine m24 --fdd TYPE --suite concurrency` (2026-12-14), booting the usual 360K image in drive A: a 720K 3.5" drive (`35_2dd`) passes; a 1.2 MB 5.25" drive (`525_2hd`) never reaches our boot sector: the M24 BIOS stops at "Fixed Disk" in its start-up diagnostics (cause not investigated, 86Box or BIOS). Both only read the 360K image; the XIOS has no 720K or 1.2 MB disk definition, so a disk in those formats still cannot be used (see `docs/research/dos-media-and-1.44mb.md`).
