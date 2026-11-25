# 03: Drop the 2.1 kernel build path

**What to build:** The build has one way to make a floppy: the all-2.0 kernel and utilities. The `--kernel` option and everything only the 2.1 path needed (2.1 kernel modules and RSPs in the image, 2.1 utilities as fallback) are removed. The 2.1 binaries remain in `vendor/` only for GENSYS and its companions. The decision is recorded in ADR 0001.

**Blocked by:** 02 (the 2.0 utilities are verified before the fallback goes)

**Status:** ready-for-agent

**Priority:** normal

- [ ] Building the floppy needs no 2.1 kernel module or 2.1 utility
- [ ] The documentation and handoff notes no longer mention `--kernel 21` as an option
- [ ] The unattended concurrency test passes on the resulting image
