# 05: Hard-disk writes work and persist

**What to build:** On the hard disk, programs can change files: `pip` copies, `era` deletes, `ren` renames, and the changes are still there after a reboot of the emulated machine.

**Blocked by:** 04

**Status:** ready-for-agent

**Priority:** normal

- [ ] A file copied with `pip` is present and correct after a reboot
- [ ] `era` and `ren` results persist across a reboot
- [ ] The directory and allocation stay consistent (checked by the host reading the HD image)
