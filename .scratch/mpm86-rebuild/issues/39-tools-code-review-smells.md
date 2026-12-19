# 39: Code-review smells in the Python tools

**What to build:** Tidy four smells that a code review of the tools found and that were left alone as judgement calls. None changes behaviour; each should leave `python tools/check.py` and the 86Box suites unchanged.

**The smells:**
1. **Module-level globals in `tools/test86.py`.** Layout and option values (for example the HD layout set from `cpmdisk.FORMATS`) live in module globals that functions read and `main` sets. Pass them in a small settings object, or build them once in one place.
2. **`timing_host.watch` duplicates `run`.** The watch loop repeats the launch, wait and cleanup steps of `run`. Share the common part.
3. **Unused `edit()` API in `tools/edit_text.py`.** The module's functions are used through its command line only. Remove the unused function, or use it from the tools that now repeat its logic.
4. **Repeated loops in `tools/check.py`.** Several checks repeat the same walk over files, suites or sources. Extract the shared loop.

**Not in scope:** new features; changes to what the tools print (their manuals in `docs/` stay true).

- [ ] `test86.py` globals replaced by passed or constructed settings
- [ ] `timing_host.watch` and `run` share their common code
- [ ] `edit()` removed or used
- [ ] `check.py` loops shared
- [ ] `python tools/check.py` passes; one 86Box suite on each machine profile run as a spot check

**Status:** needs-triage

**Priority:** low

**Blocked by:** nothing

## Comments
- 2026-12-18: Ticket written from the end-of-session list of review smells.
