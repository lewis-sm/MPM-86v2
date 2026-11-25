# 04: Boot from a hard-disk image (read path)

**What to build:** A hard-disk image of the emulated 20 MB PC1640 drive (WD1002A controller in 86Box) with a partition table entry boots through the same two-stage path (boot sector, MPMLDR, MPM.SYS) to the `0A>` prompt, and `dir` lists the files. This covers the partition table and boot sector for the hard disk, the loader's and XIOS's read access to the drive, and the disk parameters for a hard-disk volume.

**Blocked by:** 01

**Status:** ready-for-agent

**Priority:** normal

- [ ] The HD image is produced by the build scripts, not by hand
- [ ] 86Box boots the HD image (no floppy inserted) to `0A>` and `dir` shows the system files
- [ ] The floppy still boots as before
