# 03: Drop the 2.1 kernel build path

**What to build:** The build has one way to make a floppy: the all-2.0 kernel and utilities. The `--kernel` option and everything only the 2.1 path needed (2.1 kernel modules and RSPs in the image, 2.1 utilities as fallback) are removed. The 2.1 binaries remain in `vendor/` only for GENSYS and its companions. The decision is recorded in ADR 0001.

**Blocked by:** 02 (the 2.0 utilities are verified before the fallback goes)

**Status:** done

**Priority:** normal

- [x] Building the floppy needs no 2.1 kernel module or 2.1 utility
- [x] The documentation and handoff notes no longer mention `--kernel 21` as an option
- [x] The unattended concurrency test passes on the resulting image

## Comments
- Done 2026-11-25. `--kernel` and the 2.1 module/RSP/utility branches are gone from `tools/build_pc1640.py`; it now exits with a hint if `build/utils20` is missing. Only GENSYS (D2) and GENDEF (D1) still come from `vendor/mpm86-21`.
