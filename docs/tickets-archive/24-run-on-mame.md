# 24: Run and test the OS under MAME as well as 86Box (later)

**What to build:** Find out whether the images boot and the suites pass under MAME, as a second, independently written emulator, so that a bug in our XIOS is not hidden by one emulator's quirks (and the other way round, an emulator bug is not mistaken for ours). MAME has a PC1640 driver (see the MAME wiki page `Driver:pc1640`), and it can emulate the XT floppy controller, hard-disk controllers and other machines used in tickets 21-23. First pass: boot the floppy image in MAME with the stock PC1640 ROMs (MAME needs its own ROM set, supplied by the user; do not add ROMs to the repo), then the HD image; record what differs (timer and PIC behaviour, floppy and hard-disk controller timing, CRTC/EGA behaviour that our direct-video console and Alt-Fn switching rely on, keyboard). Decide how to run the unattended tests: MAME can write results by reading the image back after exit (the image is a plain file), run with `-seconds_to_run` or a Lua script, and type keys through `-autoboot_script`/the XIOS autotype we already use, so `tools/test86.py` could gain an `--emulator mame` mode. Check the MAME source for how it models the parts the OS depends on (the way ticket 21 does for 86Box with `vendor/ref/86box`).

**Blocked by:** 08 (stable build); more useful after 21 (machine profiles)

**Status:** needs-triage

**Priority:** low

- [ ] Note on how MAME boots our floppy and HD images (command line, ROM set, disk image options), or why it cannot
- [ ] `tools/test86.py` (or a sibling script) runs a suite under MAME and judges it from the image
- [ ] Concurrency and consoles suites pass on MAME, or each difference from 86Box has a recorded cause (ours or the emulator's)
- [ ] Licence note: MAME and its ROM sets are not redistributed by the repo; a `tools/vendor.json` entry only where the licence allows
