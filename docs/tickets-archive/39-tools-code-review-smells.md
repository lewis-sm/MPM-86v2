# 39: Code-review smells in the Python tools

**What to build:** Tidy four smells that a code review of the tools found and that were left alone as judgement calls. None changes behaviour; each should leave `python tools/check.py` and the 86Box suites unchanged.

**The smells:**
1. **Module-level globals in `tools/test86.py`.** Layout and option values (for example the HD layout set from `cpmdisk.FORMATS`) live in module globals that functions read and `main` sets. Pass them in a small settings object, or build them once in one place.
2. **`timing_host.watch` duplicates `run`.** The watch loop repeats the launch, wait and cleanup steps of `run`. Share the common part.
3. **Unused `edit()` API in `tools/edit_text.py`.** The module's functions are used through its command line only. Remove the unused function, or use it from the tools that now repeat its logic.
4. **Repeated loops in `tools/check.py`.** Several checks repeat the same walk over files, suites or sources. Extract the shared loop.

**Not in scope:** new features; changes to what the tools print (their manuals in `docs/` stay true).

- [x] `test86.py`: the five option globals and the seven volume-layout numbers are one `Setup` object (`SETUP.machine`, `.drive_a`, `.drive_b`, `.date`, `.fdd`, `.build`, `.volume`), where `volume` is a `cpmdisk.Format` instead of seven copied numbers; `main()` fills it in, `rebuild.py` sets `SETUP.machine`. Not done: the functions still read the one module-level `SETUP` instead of taking it as a parameter (the config writers are called from `rebuild.py`, the emulator classes and `main()`; passing it through all of them was judged more churn than gain)
- [x] `tests/timing_host.py`: `run` and `watch` share `_stamp`; they differ only in how new bytes are counted (the pipe, the file size)
- [x] `edit_text.py`: its `edit()` is used by its own command line; the "From Python" line in its help, which nothing used, is removed
- [x] `check.py`: `verdict(problems, good)` replaces the collect-then-report tail of `check_python`, `check_harness` and `check_sources`; the other checks report one combined message and keep their own form. The literal-path rule now tells you to use `SETUP.build`
- [x] `python tools/check.py` passes; `timing` on the PC1640 (86Box) and on PCE, `hdfull` on the PC1640, `concurrency` with `--drive-a 1440` on `at286` pass

**Status:** done (2026-12-19)

**Priority:** low

**Blocked by:** nothing

## Comments
- 2026-12-18: Ticket written from the end-of-session list of review smells.
- 2026-12-19: done; behaviour unchanged. `timing_host.py` lives in `tests/`, not `tools/`.
