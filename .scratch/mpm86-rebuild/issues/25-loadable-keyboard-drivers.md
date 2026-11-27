# 25: Loadable keyboard drivers (later)

**What to build:** A keyboard driver kept apart from the XIOS and loaded when needed, so that different keyboard generations can each have their own (the first for the extended keyboard with separate cursor keys that a modern PC gives 86Box), without growing the XIOS for each. The XIOS keeps its present BIOS keyboard handling as the default when no driver is loaded.

**The bug it should fix:** after toggling Num Lock under 86Box, a separate cursor key can type its number-pad digit. Cause and the failed quick fix: `docs/research/wordstar.md`, "Known problem: Num Lock and the separate cursor keys". Telling the two sets of keys apart needs a driver that reads each scan code itself (a second read of port 60h loses codes in 86Box).

**Research first.** We know of no installable-driver facility in MP/M-86 2.0; confirm that in the System Guide and the source, then choose how a driver gets in. Candidates:
- a transient program that takes over INT 09h and stays in memory (what keeps its memory from being freed, and what happens on ABORT?);
- a resident system process added by GENSYS (chosen at build time, so not "when needed" unless every driver is built in and one is selected at run time);
- a hook in the XIOS (a far pointer a loader fills in) so a driver replaces only the key translation.

Whatever the route, settle: the interface between XIOS and driver (scan code in, characters out, per console), how it lives with the Alt-Fn console switch and the cursor-pad mapping (`curskey`; per-program mappings belong here too), unloading, and the licence of any code borrowed.

Also find out what a real PC1640 keyboard sends. The owner expects the bug not to occur there because those extra keys do not exist; this is not verified (86Box gives its PC1640 a scan code table with E0 codes, `scancode_pc200` in `m_amstrad.c`).

**Blocked by:** none; related to 20 (key mappings for applications) and 21 (machine profiles)

**Status:** needs-triage

**Priority:** low

- [ ] Note in `docs/research/` on how a driver can be loaded under MP/M-86, with the chosen design (an ADR if it changes the XIOS interface)
- [ ] The XIOS works as now with no driver loaded
- [ ] An extended-keyboard driver: separate cursor keys always move, the number pad follows Num Lock, however often it is toggled
- [ ] Checked by hand in 86Box (autotype raises no keyboard interrupt), or a test that injects real scan codes
