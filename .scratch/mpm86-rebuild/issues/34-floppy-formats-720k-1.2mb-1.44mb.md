# 34: Disks of 720K, 1.2 MB and 1.44 MB (XIOS definitions)

**What to build:** Let MP/M-86 here use floppies bigger than 360K. Today the XIOS has one floppy definition (`xios/PC360.LIB.generated`, 360K), so a disk in another format cannot be read or written, whatever drive it is in. `tools/cpmdisk.py` already makes 720K images (`--format 720`, "MP/M here cannot read it yet"). Needed per format: a disk parameter block (DPB) in the XIOS, the sector count and head/track limits for `setchs` and the boot sector (`bootcfg.lib`), the matching `diskdef` in `tools/diskdefs`, and a drive-type or media check so the XIOS picks the right definition. Where each format may go is the owner's rule from 2026-11-25: on the PC1640 drive A stays 360K 5.25" (BIOS limit) and 720K is drive B only; the larger drives are for the other machines (M24 first).

**Findings so far (ticket 21, 2026-12-14, `docs/research/olivetti-m24.md`):**
- M24 in 86Box with a 720K 3.5" drive (`--fdd 35_2dd`): our 360K image boots and `concurrency` passes.
- M24 with a 1.2 MB 5.25" drive (`--fdd 525_2hd`): the BIOS stops at "Fixed Disk" in its start-up diagnostics, before our boot sector. Cause not found (BIOS or 86Box); a first step is to see whether it also hangs with no disk in the drive, and on other machines.
- 1.44 MB (`35_2hd`) not tried.
- Design background: `docs/research/dos-media-and-1.44mb.md`.

- [ ] Find why the M24 BIOS hangs with a 1.2 MB drive (or record that no workaround exists). The ROM's switch (port 67h) has only the 360K/720K choice and no 1.2 MB drive type, so the M24 may not support one
- [x] 720K definition for drive B: (`--drive-b 720`; PC1640 passes `test86.py --hd --drive-b 720 --suite hddrives`: a 400K file read, a file written past it). also passes on the M24 (see the 2026-12-15 comment). 720K as the boot drive A: works on the M24 (`--drive-a 720`, `concurrency` and `utils`); the PC1640's BIOS makes A: 360K
- [ ] 1.2 MB and 1.44 MB definitions, if the drives work on a machine we support
- [ ] `docs/disk-tool.md`, `docs/divergences.md` (if DRI code changes) and `docs/machines.md` updated

**Status:** in progress (720K done; 1.2 MB and 1.44 MB open: the M24's ROM has no switch for them)

**Priority:** low

**Blocked by:** nothing; ticket 19's host tool already writes the 720K image

## Comments
- 2026-12-15: 720K drive B: works on the PC1640. The M24 first failed with BIOS status 04 on every read. Reading the M24 BIOS ROM showed why: its INT 13h reads a drive-type switch (port 67h bit 0, set when any drive is a 3.5" 720K) and then double-steps all drives unless bit 7 of the head number is set (`FE805`: DH xor switch; the seek at `FEEF2` doubles the cylinder when DH bit 7 is set after that). The XIOS now ORs `dhbit` into DH for B: on the M24 (`bios_720_head_bit` in `tools/machines.py`); `hddrives --drive-b 720` passes on both machines. Function 17h (media type) was tried first and is not used.
- 2026-12-15 (later): 720K boot drive A: on the M24: `tools/build_pc1640.py --machine m24 --drive-a 720` (`mkfloppy.build(fmt="720")`, `xios/LDBIOS.A86` and `ldrives.lib` take `dhbit` like the XIOS); `test86.py --machine m24 --drive-a 720` passes `concurrency` and `utils`; the default 360K builds, HD boots and the `--drive-b 720` suite are unchanged. Left in this ticket: 1.2 MB and 1.44 MB.
