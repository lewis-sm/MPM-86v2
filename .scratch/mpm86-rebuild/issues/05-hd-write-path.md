# 05: Hard-disk writes work and persist

**What to build:** On the hard disk, programs can change files: `pip` copies, `era` deletes, `ren` renames, and the changes are still there after a reboot of the emulated machine.

**Blocked by:** 04

**Status:** done

**Priority:** normal

- [x] A file copied with `pip` is present and correct after a reboot
- [x] `era` and `ren` results persist across a reboot
- [x] The directory and allocation stay consistent (checked by the host reading the HD image)

## Comments
- Done 2026-11-25. `python tools/build_pc1640.py --hd --test hdp1` and `--test hdp2`, then `python tools/test86.py --hd --suite hdpersist` (about 2 min, 12/12 PASS). Boot 1 runs pip (small file and a copy of MPM.SYS, several extents), era, ren; the host reads the disk back and checks the files and the allocation (no block used twice or out of range). The host then swaps in the second MPM.SYS (different autotype text, same size), boots again, and the guest lists and types the files, then erases one more. Also fixed the host reader for EXM 1 (an entry holds two logical extents).
