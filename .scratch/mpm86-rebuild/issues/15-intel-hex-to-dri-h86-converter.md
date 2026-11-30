# 15: Converter from Intel hex (OH86) to DRI H86 (optional)

**What to build:** A small tool that turns the Intel hex our pipeline produces (OH86) into DRI's H86 record format (types 81h-85h), so the rebuilt MP/M GENCMD can be tested properly. Write it from the reader in `MPM-86 2.0 SOURCES/08/GENCMD.PLM`; no DRI `h86` source exists (checked in the SEPPDROID reference repo, see `docs/research/ref-seppdroid-repo.md`). Real DRI-written samples for comparison: `.H86` files on disk 04 of the 2.0 sources.

**Blocked by:** None (can start immediately)

**Status:** wontfix (2026-11-30: not needed)

**Priority:** low (optional)

- [ ] Converter reproduces a DRI sample (for example MPMLDR.H86) from equivalent input, or its output is accepted by the rebuilt MP/M GENCMD
- [ ] The utilities suite runs the MP/M GENCMD on a converted file and checks the resulting .CMD

## Comments
- A forum post (user-supplied 2026-11-25) about compiling CP/M-86 from source confirms ASM86 writes DRI H86 (Intel-style hex plus segment records), not plain Intel hex, and that someone wrote an H86TOHEX tool whose last output line needed manual replacement with `:00000001FF`. That is the opposite direction to this ticket, and no source or link was given; useful only as confirmation of the format.
- Link supplied by the user for later (not downloaded or checked, licence unknown): https://www.s100computers.com/Software%20Folder/CPM86/Files%20To%20Build%20CPM86.zip. It should hold the files the post mentions (H86TOHEX, FBIOS, MAKE86.SUB). Do not add it to `tools/vendor.json` without checking what it contains and under what terms.
- 2026-11-30: no converter is needed. The rebuilt GENCMD failed on every input because of a bug in our rebuild, fixed in ticket 27; it reads both DRI H86 and Intel hex, and the utilities suite runs it on ASM86 output.
