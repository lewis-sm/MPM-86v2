# 27: Every User's Guide utility on the disk images

**What to build:** Both disk images carry every command in the User's Guide's summary table. Where our build on the PC makes one redundant, a small program says what to do instead, and the documentation says so.

**Blocked by:** None

**Status:** done (2026-11-30)

- [x] ASM86, DDT86, STOPSPLR and SUBMIT on the images, run by the utilities suite
- [x] GENSYS and MPMLDR pointer programs
- [x] Documented (`docs/utilities.md`)

## Comments
- 2026-11-30: owner reported ASM86, DDT86, GENSYS, MPMLDR, STOPSPL and SUBMIT missing from the hard-disk image.
- 2026-11-30: done. The utilities suite passes in 86Box (also hdboot, hdfull, hddrives, serial). Found and fixed on the way: our GENCMD wrote empty .CMD files and PIP [H] had the same hex-reading bug (see `docs/research/utilities-rebuild.md`). The first hddrives run stopped with a script error while starting the emulator; the message was not captured and the rerun passed.
