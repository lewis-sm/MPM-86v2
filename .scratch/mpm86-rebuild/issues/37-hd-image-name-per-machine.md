# 37: Hard-disk image name is shared by the PC1640 and the 286 AT

**What to build:** Give each machine its own hard-disk image file, so that building one machine's hard disk no longer overwrites another's.

**Found while:** ticket 22 (the `at286` profile). The `at286` profile uses `"hd": "pchd"`, the same build folder as the `pc1640`, so both write `build/pchd/mpm86-pchd.img`. A build for one replaces the image for the other. The build keeps the old copy as `.previous.img`, which limits the loss to one generation.

**Design points to settle first:**
- Whether the folder name carries the machine (`build/at286hd/...`) or only the image name does. `machines.build_dir` already adds `-a<fmt>` or `-b<fmt>` for floppy formats; the machine name would be a new part of the same rule.
- The PC1640 and AT images are the same bytes today (the AT only changes the 86Box setup), so sharing is a saving as well as a hazard. Decide whether that saving matters; the build takes a few minutes, not hours.
- The M24 already has its own folder (5-head mapping), so it is not affected.

**Docs to update with the change:** `docs/machines.md`, `docs/image-manifest.md` if paths appear, `docs/NEXT.md`, README run commands, `tools/test86.py --run` (its `run-<tag>` folder is named from the same tag).

- [x] Decision recorded: the profile's `floppy` and `hd` tags name the folder and image (`build/at286`, `build/at286hd`, `mpm86-at286.img`, `mpm86-at286hd.img`); the `-a/-b` rule adds to them (`build/at286-a1440`); the settings files stay shared
- [x] `machines.py` writes each machine's images to its own path; `check.py` passes; `concurrency` (floppy) and `hdfull` (HD) pass on `at286` from the new folders
- [x] Existing `.previous.img` behaviour kept (unchanged code)
- [x] Docs updated: `docs/machines.md` (paths, `--run` folder, how to copy a disk over); the other docs name only the PC1640's paths

**Status:** done (2026-12-19)

**Priority:** low

**Blocked by:** nothing

## Comments
- 2026-12-18: Ticket written from the end-of-session review of ticket 22 and 34.
- 2026-12-19: done by changing the `at286` profile's tags only. Your AT hard disk in `build/pchd` is now the PC1640's alone; the AT's next `--hd` build starts in `build/at286hd` (copy the image there first to keep your files).
