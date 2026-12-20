# 30: Re-create the MP/M-86 distribution disks as floppy images

**What to build:** A scripted build of two 5.25" IBM PC format floppy images holding, as nearly as we can, the files of the two original MP/M-86 distribution disks. The file lists are in `floppy_images/MPM-86 Distribution Disks.md` (owner's; untracked when this ticket was written).

**Blocked by:** None

**Status:** done (2026-12-04)

**Priority:** low

## Where the files can come from

A first look by file name only (2026-12-04); contents and versions are not checked.

- **The list has three likely typos:** `LD8DOS.H86` is read as `LDBDOS.H86`, and `LDBlOS.A86` / `.H86` (small L) as `LDBIOS.A86` / `.H86`.
- **System files** (disk 1): all but two have a file of the same name in the 2.0 source archive (`vendor/dri-src/x/01`, `02`, `04`, `05`) or in our build of it (`build/stock`, `build/utils20`).
- **`MPM.SYS`:** has to be generated. For a distribution disk that means the stock sample XIOS (`04`), not our PC1640 one.
- **`GENSYS.CMD`:** not in the 2.0 sources; the only working copy we have is from MP/M-86 2.1 (`vendor/mpm86-21/D2`).
- **Commands** (disk 2): `tools/build_utils.py` builds them from the 2.0 sources (`build/utils20`), except `SUBMIT.CMD` (`build/stock/05`) and `GENCMD.CMD` / `PIP.CMD`, to be confirmed as the rebuilt ones and not the host tools of the same name.

## To decide

- **Disk format.** "IBM PC format" can mean the IBM PC CP/M-86 320K layout (`cpmdisk.py` format `320`; our MP/M cannot read it) or the 360K layout our system reads (`360`). Which is wanted, or both?
- **Bootable or not.** The listed files include no boot track contents. Default: data disks only.
- **`XIOS.A86`, `XIOS.MPM`, `MPM.SYS`:** the DRI sample ones (default, as distributed), not ours.

## Constraints

- The images hold DRI and 2.1 binaries: build them into the git-ignored `build/`, never commit or publish them.
- Each file records its origin: original DRI binary, rebuilt by us from 2.0 source, or taken from another release.

## Acceptance

- [x] A script builds both images from a clean checkout (after `tools/fetch.py` and the existing builds)
- [x] Every listed file is on its disk, or its absence is explained
- [x] A note lists each file's origin and version, and how it differs from the original where that is known
- [x] The images check clean with `cpmdisk.py`, and the files read back (in 86Box if the format allows)
- [x] The disk tool manual is updated if the script or a new format changes what it describes

## Comments

- 2026-12-04: owner: make both formats. Built by `tools/build_distdisks.py` (`docs/distribution-disks.md`): data disks, DRI's sample XIOS, DRI's own files wherever the 2.0 archive has them. Both 360K disks were copied off in 86Box and match byte for byte (files over 16K copied by name: ticket 31). The 320K disks are checked on the PC only; MP/M here cannot read them.
