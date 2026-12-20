# MP/M-86 2.0 rebuild

Rebuild MP/M-86 (Multi-Programming Monitor for the 8086) 2.0 from the Digital Research source, with a custom XIOS for an Amstrad PC1640 (8086), bootable from a floppy .IMG and from a hard-disk image under emulation.

## Requirements

- Initial hardware target: [8086] Amstrad PC1640, most likely run under a modern emulator.
- Build host: DOSBox-X (preferred). Boot/test target: 86Box (PC1640 machine); DOSBox-X boot is best-effort.
- Produce a bootable floppy .IMG and also support install/boot from a hard-disk image.
- Use the era toolchain (PLM86, ASM86/RASM86, LINK86/LOC86, GENCMD, GENSYS) where possible; modern equivalents only where an era tool cannot be used, with each exception documented.
- The repo starts private and is intended to become redistributable (owner's decision: the DRI binaries are treated as open source; this is not independently verified, see `docs/research/mpm86-source-and-toolchain.md`).

## Decisions that still apply

- Licence (2026-11-25): our own work is MIT (`LICENSE`); DRI-derived files and other third-party material keep their own terms (`NOTICE.md`). `README.md` is the general-audience description of the project, its features and limitations; update it when a feature lands or a limitation goes away.
- "Done": a scripted build from a clean checkout yields floppy and HD images that boot to the MP/M-86 prompt on the target and run at least two concurrent user processes.
- Build scripts are Python 3. Vendor source/binaries are fetched into a git-ignored `vendor/` directory with recorded SHA-256 checksums (`python tools/fetch.py` populates and verifies it from `tools/vendor.json`; `docs/NEXT.md` lists what `vendor/` holds).
- Drive letters (owner, 2026-11-27): on the hard-disk system A: and B: are floppies, C: the hard disk and system drive.

## Working rules

- `docs/history.md` - the dated decisions and status log (toolchain choices, XIOS design, milestones). Read it when you need to know why something is the way it is.
- Never commit or publish built images, ROMs (including the M24's and the OGC font), the Intel tools, 2.1/CompuPro binaries, manuals, or third-party applications and disk images. `vendor/` and `build/` are git-ignored; loose `.img`, `.pdf` and similar files in the repo root are the owner's, leave them alone.
- Scratch scripts, logs and backups go in the session scratchpad, or loose in `.scratch/` (git-ignored). To change a text file with exact replacements, keeping CRLF, use `tools/edit_text.py`.
- A test harness that talks to an emulator needs two facts checked in the emulator's own source or binary before you build on them: that the feature exists (PCE's `doc/char-drivers.txt` lists a `tcp` serial driver the Windows build does not have), and which section of its config file a key is read from (86Box reads `time_sync` from `[Machine]`: `vendor/ref/86box/src/config.c`).

## Where things are

- `python tools/check.py` - fast checks before every commit (the pre-commit hook runs it after `python tools/check.py --install`): sources and tools parse, test and build suites agree, floppy and HD images build. The 86Box suites (`tools/test86.py --build [--hd] --suite <name>`) are the slow second line.
- `vendor/ref/86box` - 86Box source (optional, `python tools/fetch.py --only 86box-src`): read it for how the emulator models the floppy/hard-disk controllers, timers and machines before guessing.

- `docs/divergences.md` - every place we differ from DRI's MP/M-86 2.0; update it in the same commit as any change to DRI code, how it is built, or what replaces it.
- `docs/sysgen.md` - user manual for the system generation settings (`tools/sysgen.py`, `--gensys`); update it in the same commit as any change to them.
- `docs/disk-tool.md` - user manual for `tools/cpmdisk.py`. A change to what any script does that the manual describes (the disk tool, the image builders, the install scripts) updates the manual in the same commit.
- `docs/machines.md` - machine profiles (`tools/machines.py`, `tools/build_m24.py`, `--machine`); update it when a profile changes.
- `docs/NEXT.md` - handoff: current state, how to rebuild and run, ordered to-do list. Read this first when resuming.

- `docs/research/` - source/toolchain research and System Guide notes (the original build outline in this file was found to contain errors; the corrections are listed there).
- `GLOSSARY.md` - project terms.
- `src/` vendor source, `xios/` our XIOS, `tools/` scripts, `build/` output, `vendor/` fetched material (git-ignored).

## Agent skills

### Issue tracker

Issues are Gitea issues in this repository (issues 1 to 39 are the original tickets; their frozen files are in `docs/tickets-archive/`). See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.
