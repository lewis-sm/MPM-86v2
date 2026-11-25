# 06: Unattended hard-disk test

**What to build:** The host test has an HD mode: it boots the HD image, runs the two-concurrent-process test and a file write-and-verify, reads the result back from the image, and prints PASS or FAIL. With the floppy test this satisfies the project's definition of done for the target machine.

**Blocked by:** 05

**Status:** ready-for-agent

**Priority:** normal

- [ ] One command runs the HD test and exits 0 only on PASS
- [ ] The result does not depend on host window focus or keystroke injection
- [ ] The floppy test still passes
