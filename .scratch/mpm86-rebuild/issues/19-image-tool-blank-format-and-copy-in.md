# 19: Disk image tool: create, format, copy files in (quality of life, later)

**What to build:** A host utility that creates blank floppy (and HD) images, formats them as MP/M-86 (CP/M-86) volumes, and copies files from a local directory into the image, with options for drive format and the CP/M user area (0-15), plus list, extract and delete. Works on Linux and Windows. We already have `tools/mkfloppy.py` and `tools/mkhd.py` (build-time only, fixed layouts, user 0 only) and a reader in `tools/test86.py`; the first step is to compare existing open source tools (for example cpmtools with its diskdefs, and similar) for how they would handle our formats (360K DSDD 8x512 ... 36 records/track, 2K blocks; 20 MB HD with 16-bit block pointers, EXM 1, 4K blocks, 4 reserved tracks) and for Linux and Windows availability and licence, and decide: wrap/adopt one, or generalise our own scripts (a small Python module that works on both). Whichever is chosen, understand and document the diskdef for each of our formats and test with a round trip.

**Blocked by:** None (can start immediately); sensible after 08

**Status:** done (2026-11-29, without MS-DOS (FAT12) images)

**Priority:** low

- [x] Research note comparing existing tools (formats, Linux/Windows, licence) and the decision
- [x] `tools/` command to create a blank image of a chosen format and format it
- [x] Copy files in from a directory with drive and user area specified; list/extract/delete
- [x] Round trip: image written by the tool boots/reads under MP/M-86, and images from the build can be read by the tool
- [x] Documented use on both Linux and Windows

## Comments
- Scope 2026-11-25 (from the ticket 13 research): also handle FAT12 (MS-DOS) images, so DOS-format files can be put into and taken out of MP/M images on the host, and cover 360K and 720K native MP/M images (see `docs/research/dos-media-and-1.44mb.md`). 720K is for drive B only on the PC1640 (drive A stays 360K 5.25", a BIOS limit). Keep a 1.44 MB definition but treat it as for the other 86Box machines (tickets 21-23), not the PC1640.
- 2026-11-29: `tools/cpmdisk.py` (use: `docs/disk-tool.md`; comparison, decision and checks: `docs/research/disk-image-tools.md`). 360K, 720K and hard-disk formats; checked against cpmtools and under MP/M-86. 720K images cannot be read by MP/M here until the XIOS has a 720K drive B definition. FAT12 not done.
- 2026-11-29: the owner decided to leave out FAT12 images; this replaces that part of the 2026-11-25 scope.
