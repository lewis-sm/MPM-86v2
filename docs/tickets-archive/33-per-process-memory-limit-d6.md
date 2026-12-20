# 33: Enforce "maximum paragraphs per process" (prototype D6, kernel change)

**What to build:** Make the system setting "Maximum paragraphs per process" (`mmp` in SYSDAT, `max_paragraphs_per_process` in `tools/sysgen.py`) do what its name says. MP/M-86 2.0 stores it and only STAT displays it: with it set to 3000 and one 7000-paragraph partition, a process is still given 6FC5 paragraphs, and 4000h can be had (`python tools/test86.py --suite maxmem --build`; findings in `docs/sysgen.md`). A prototype first; the decision to adopt it is separate.

**Why it might be worth it:**
- SuperCalc (`docs/research/real-software.md`) asks for the largest block (function 53) and allocates it again while the reply says "more available", which the kernel always says, so it takes every free partition and another console gets "out of memory". A per-process total would stop it at its allowance.
- The setting would work as documented, and `tools/sysgen.py`'s warning ("under 1000, larger programs will not load") would be true.

**Design sketch (read from the source, not built):**
- Where: `malloc_entry` in `vendor/dri-src/x/02/MEMORY.MEM`, the one place every allocation passes (functions 53 to 56 through `CPMMEM.MEM`'s `getmemory`, and the program loader). At `mall_pdver`, where the PD is known.
- Skip it all when `mmp` is FFFF, so the shipped default behaves exactly as now.
- Otherwise add up `ms_length` over the PD's `p_mem` list (each length is the allocated one; cap the sum at FFFF), let `allowed = mmp - used` (floor 0), fail with `e_no_memory` through `mall_err` (frees the descriptor) if `allowed` is 0 or the request's minimum is above it, else lower the request's maximum to `allowed`.
- A program's own code and data count against the limit. Function 53 asks for min 0, so `allowed = 0` must fail, not return an empty block.
- About 25 lines of assembly. `vendor/dri-src` stays unedited: the change is applied to the compiled copy (a source-fix step in `tools/build_stock.py`, like `SOURCE_FIXES` for the utilities), numbered D6 in `docs/divergences.md` with `MPM86-REBUILD CHANGE D6` comments. It would be the project's first kernel change.

**Open questions:**
- What DRI meant: total memory per process (assumed) or the largest single block. Check the System Guide notes in `docs/research/`.
- Whether SuperCalc then stops cleanly (it may loop on the failure), and WordStar and the other applications still load at the default and at a low value.
- Whether resident system processes (TMP, CLOCK, MPMSTAT) load when the value is low.
- Policy: this and ticket 26 are both kernel changes, and the owner chose "no kernel change" for 26 (2026-11-27). Decide them together.

**Blocked by:** owner's decision on kernel changes (see 26)

**Status:** needs-triage

**Priority:** low

- [ ] Prototype built on a scratch copy of the kernel; the `maxmem` suite turned round (3000 enforced) passes
- [ ] SuperCalc with two consoles tried at a limit; WordStar, dBASE load and run unchanged at the default FFFF
- [ ] Owner decides: adopt (D6 in `docs/divergences.md`, ADR for the kernel policy) or drop
- [ ] If adopted: `docs/sysgen.md` no longer says the setting does nothing

## Comments

- 2026-12-13: written up after `maxmem` showed the setting is ignored. Analysis only; nothing built.
