# 34: Disks of 720K, 1.2 MB and 1.44 MB (XIOS definitions)

**What to build:** Let MP/M-86 here use floppies bigger than 360K. Today the XIOS has one floppy definition (`xios/PC360.LIB.generated`, 360K), so a disk in another format cannot be read or written, whatever drive it is in. `tools/cpmdisk.py` already makes 720K images (`--format 720`, "MP/M here cannot read it yet"). Needed per format: a disk parameter block (DPB) in the XIOS, the sector count and head/track limits for `setchs` and the boot sector (`bootcfg.lib`), the matching `diskdef` in `tools/diskdefs`, and a drive-type or media check so the XIOS picks the right definition. Where each format may go is the owner's rule from 2026-11-25: on the PC1640 drive A stays 360K 5.25" (BIOS limit) and 720K is drive B only; the larger drives are for the other machines (M24 first).

**Findings so far (ticket 21, 2026-12-14, `docs/research/olivetti-m24.md`):**
- M24 in 86Box with a 720K 3.5" drive (`--fdd 35_2dd`): our 360K image boots and `concurrency` passes.
- M24 with a 1.2 MB 5.25" drive (`--fdd 525_2hd`): the BIOS stops at "Fixed Disk" in its start-up diagnostics, before our boot sector. Cause not found (BIOS or 86Box); a first step is to see whether it also hangs with no disk in the drive, and on other machines.
- 1.44 MB (`35_2hd`) not tried.
- Design background: `docs/research/dos-media-and-1.44mb.md`.

- [x] Find why the M24 BIOS hangs with a 1.2 MB drive (or record that no workaround exists): no workaround; the M24's BIOS (even v1.44) supports only 360K 5.25 inch and up to 720K 3.5 inch drives, two at most (https://www.retrospace.net/infoseiten/readm.php?id=125, found by the owner 2026-12-18). The ROM's switch (port 67h) has only the 360K/720K choice and no 1.2 MB drive type, so the M24 may not support one
- [x] 720K definition for drive B: (`--drive-b 720`; PC1640 passes `test86.py --hd --drive-b 720 --suite hddrives`: a 400K file read, a file written past it). also passes on the M24 (see the 2026-12-15 comment). 720K as the boot drive A: works on the M24 (`--drive-a 720`, `concurrency` and `utils`); the PC1640's BIOS makes A: 360K
- [x] 1.2 MB and 1.44 MB definitions, if the drives work on a machine we support (286 AT: `--drive-a`/`--drive-b 1200` and `1440`; the PC1640 and M24 do not take them as drive A:)
- [x] `docs/disk-tool.md`, `docs/divergences.md` (if DRI code changes) and `docs/machines.md` updated

**Status:** done (720K works on the PC1640 as B: and on the M24 and 286 AT as A:; 1.2 MB and 1.44 MB work on the 286 AT; the M24's BIOS takes no more than 720K)

**Priority:** low

**Blocked by:** nothing; ticket 19's host tool already writes the 720K image

## Comments
- 2026-12-15: 720K drive B: works on the PC1640. The M24 first failed with BIOS status 04 on every read. Reading the M24 BIOS ROM showed why: its INT 13h reads a drive-type switch (port 67h bit 0, set when any drive is a 3.5" 720K) and then double-steps all drives unless bit 7 of the head number is set (`FE805`: DH xor switch; the seek at `FEEF2` doubles the cylinder when DH bit 7 is set after that). The XIOS now ORs `dhbit` into DH for B: on the M24 (`bios_720_head_bit` in `tools/machines.py`); `hddrives --drive-b 720` passes on both machines. Function 17h (media type) was tried first and is not used.
- 2026-12-15 (later): 720K boot drive A: on the M24: `tools/build.py --machine m24 --drive-a 720` (`mkfloppy.build(fmt="720")`, `xios/LDBIOS.A86` and `ldrives.lib` take `dhbit` like the XIOS); `test86.py --machine m24 --drive-a 720` passes `concurrency` and `utils`; the default 360K builds, HD boots and the `--drive-b 720` suite are unchanged. Left in this ticket: 1.2 MB and 1.44 MB.
- 2026-12-18: 1.2 MB and 1.44 MB done on the 286 AT (`at286`, ticket 22). The XIOS, loader and boot sector needed no code change: `tools/cpmdisk.py` has formats `1200` (80 x 2 x 15, 296 blocks of 4K) and `1440` (80 x 2 x 18, 355 blocks of 4K), both with 256 directory entries; `build.py` makes the `diskdef` line and `spt1` from the format; `--drive-a` and `--drive-b` take `1200` and `1440`. On the AT, `concurrency` and `utils` pass for both as drive A:, `hddrives` for both as drive B:. The M24 does not boot a 1.44 MB disk (stops at "Primary Boot-Strap"; a 360K disk does boot with a 1.44 MB drive) and hangs at "Fixed Disk" with a 1.2 MB drive, so its `--drive-a` stays 360 and 720. The open box was why the 1.2 MB drive hangs the M24's BIOS: closed the same day, it is a BIOS limit (360K 5.25 inch and 720K 3.5 inch drives only, per https://www.retrospace.net/infoseiten/readm.php?id=125), so nothing in our build can change it.
