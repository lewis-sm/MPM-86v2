# 34: Disks of 720K, 1.2 MB and 1.44 MB (XIOS definitions)

**What to build:** Let MP/M-86 here use floppies bigger than 360K. Today the XIOS has one floppy definition (`xios/PC360.LIB.generated`, 360K), so a disk in another format cannot be read or written, whatever drive it is in. `tools/cpmdisk.py` already makes 720K images (`--format 720`, "MP/M here cannot read it yet"). Needed per format: a disk parameter block (DPB) in the XIOS, the sector count and head/track limits for `setchs` and the boot sector (`bootcfg.lib`), the matching `diskdef` in `tools/diskdefs`, and a drive-type or media check so the XIOS picks the right definition. Where each format may go is the owner's rule from 2026-11-25: on the PC1640 drive A stays 360K 5.25" (BIOS limit) and 720K is drive B only; the larger drives are for the other machines (M24 first).

**Findings so far (ticket 21, 2026-12-14, `docs/research/olivetti-m24.md`):**
- M24 in 86Box with a 720K 3.5" drive (`--fdd 35_2dd`): our 360K image boots and `concurrency` passes.
- M24 with a 1.2 MB 5.25" drive (`--fdd 525_2hd`): the BIOS stops at "Fixed Disk" in its start-up diagnostics, before our boot sector. Cause not found (BIOS or 86Box); a first step is to see whether it also hangs with no disk in the drive, and on other machines.
- 1.44 MB (`35_2hd`) not tried.
- Design background: `docs/research/dos-media-and-1.44mb.md`.

- [ ] Find why the M24 BIOS hangs with a 1.2 MB drive (or record that no workaround exists)
- [ ] 720K definition in the XIOS, `cpmdisk.py` and `tools/diskdefs` agree, a test that reads and writes a 720K disk as drive B (PC1640) or A (M24)
- [ ] 1.2 MB and 1.44 MB definitions, if the drives work on a machine we support
- [ ] `docs/disk-tool.md`, `docs/divergences.md` (if DRI code changes) and `docs/machines.md` updated

**Priority:** low

**Blocked by:** nothing; ticket 19's host tool already writes the 720K image
