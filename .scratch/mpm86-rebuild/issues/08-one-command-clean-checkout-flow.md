# 08: One command from a clean checkout to passing tests

**What to build:** On a fresh clone (with the manual downloads in place) one command fetches `vendor/`, builds the Docker image, rebuilds the kernel modules and utilities, builds the floppy and HD images, and runs the unattended floppy and HD tests, ending with a single PASS or FAIL. This is the project's "done" check.

**Blocked by:** 03, 06, 07

**Status:** ready-for-agent

**Priority:** normal

- [ ] Verified in a brand-new directory cloned from the repository, not in the working copy
- [ ] The run needs no hand-edited files and no host keystrokes
- [ ] The handoff notes describe this single command as the rebuild procedure
