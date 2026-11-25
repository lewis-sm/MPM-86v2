# 15: Converter from Intel hex (OH86) to DRI H86 (optional)

**What to build:** A small tool that turns the Intel hex our pipeline produces (OH86) into DRI's H86 record format (types 81h-85h), so the rebuilt MP/M GENCMD can be tested properly. Write it from the reader in `MPM-86 2.0 SOURCES/08/GENCMD.PLM`; no DRI `h86` source exists (checked in the SEPPDROID reference repo, see `docs/research/ref-seppdroid-repo.md`). Real DRI-written samples for comparison: `.H86` files on disk 04 of the 2.0 sources.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Priority:** low (optional)

- [ ] Converter reproduces a DRI sample (for example MPMLDR.H86) from equivalent input, or its output is accepted by the rebuilt MP/M GENCMD
- [ ] The utilities suite runs the MP/M GENCMD on a converted file and checks the resulting .CMD
