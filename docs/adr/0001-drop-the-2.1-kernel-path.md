---
status: accepted
---

# Drop the 2.1 kernel build path

The project builds MP/M-86 2.0 from source: kernel, loader, XIOS and, since 2026-11-25, all utilities (PL/M-86 sources on disks 7-9, built with Intel PLM86). The `--kernel 21` option of the floppy build, which used the prebuilt 2.1 kernel modules and utilities, only existed as a stopgap while no matching 2.0 utilities could be built. Now that the all-2.0 set boots and passes the concurrency test, we drop the 2.1 path: there is no 2.1 source to build from, the 2.1 kernel does not match the 2.0 utilities and sources, and keeping two kernels doubles the test matrix.

The 2.1 binaries stay in `vendor/` for two narrow uses: GENSYS (the only GENSYS we have, run under emu2 by `tools/gensys.py`) and its GENDEF/GENCMD companions where needed. The 2.1 kernel, utilities and RSPs are no longer built into any image.
