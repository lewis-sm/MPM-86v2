# 08: One command from a clean checkout to passing tests

**What to build:** On a fresh clone (with the manual downloads in place) one command fetches `vendor/`, builds the Docker image, rebuilds the kernel modules and utilities, builds the floppy and HD images, and runs the unattended floppy and HD tests, ending with a single PASS or FAIL. This is the project's "done" check.

**Blocked by:** 03, 06, 07

**Status:** done (2026-11-26)

**Priority:** normal

- [x] Verified in a brand-new directory cloned from the repository, not in the working copy
- [x] The run needs no hand-edited files and no host keystrokes
- [x] The handoff notes describe this single command as the rebuild procedure

## Comments

2026-11-26: `python tools/rebuild.py` (`--full` for every suite). Verified in a new clone of the repository (with this ticket's changes applied, before they were committed) whose `vendor/` held only the PL/M-86 download: `--full` ended `PASS` in 11 min 13 s, all six suites. The Docker image was rebuilt once with `--no-cache` beforehand; the clone's run used that cache.

The first clean run failed and exposed: `build_stock.py` had always exited 1 on the six known differences from the shipped files (now accepted explicitly, nothing else is). Fixed along the way: the tests read a hand-made `build/86box/86box.cfg` (now generated), the emu2 commit in the Dockerfile was not pinned, and the hard-disk controller ROM was not a required vendor item.
