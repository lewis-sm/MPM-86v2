# 04: Boot from a hard-disk image (read path)

**What to build:** A hard-disk image of the emulated 20 MB PC1640 drive (WD1002A controller in 86Box) with a partition table entry boots through the same two-stage path (boot sector, MPMLDR, MPM.SYS) to the `0A>` prompt, and `dir` lists the files. This covers the partition table and boot sector for the hard disk, the loader's and XIOS's read access to the drive, and the disk parameters for a hard-disk volume.

**Blocked by:** 01

**Status:** done

**Priority:** normal

- [x] The HD image is produced by the build scripts, not by hand
- [x] 86Box boots the HD image (no floppy inserted) to `0A>` and `dir` shows the system files
- [x] The floppy still boots as before

## Comments
- Done 2026-11-25. `python tools/build_pc1640.py --hd` builds the image; `python tools/build_pc1640.py --hd --test hdboot` then `python tools/test86.py --hd --suite hdboot` boots it with no floppy (PASS in about 60 s). The floppy concurrency and consoles suites still pass. Details in `docs/research/pc1640-first-boot.md`. Writing already works (SCR's dump file landed on the disk), so ticket 05 is mostly the reboot-persistence test.

2026-11-27: drive letters changed at the owner's request: A: and B: floppies, C: hard disk (system drive); suite `hddrives`.
