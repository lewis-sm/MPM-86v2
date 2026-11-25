# 06: Unattended hard-disk test

**What to build:** The host test has an HD mode: it boots the HD image, runs the two-concurrent-process test and a file write-and-verify, reads the result back from the image, and prints PASS or FAIL. With the floppy test this satisfies the project's definition of done for the target machine.

**Blocked by:** 05

**Status:** done

**Priority:** normal

- [x] One command runs the HD test and exits 0 only on PASS
- [x] The result does not depend on host window focus or keystroke injection
- [x] The floppy test still passes

## Comments
- Done 2026-11-25. `python tools/test86.py --hd --suite hdfull --build` builds the HD image with the test text, boots it with no floppy, and checks CTEST PASS (two concurrent processes), pip copies of a small file and of MPM.SYS, and directory/allocation consistency (PASS in about 64 s, exit 0 only if all pass). `--build` also works for the floppy default (`python tools/test86.py --build`, PASS in 88 s). No window focus or key injection is used (the XIOS types the text itself).
