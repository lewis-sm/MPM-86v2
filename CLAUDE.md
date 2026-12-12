# MP/M-86 2.0 rebuild

Rebuild MP/M-86 (Multi-Programming Monitor for the 8086) 2.0 from the Digital Research source, with a custom XIOS for an Amstrad PC1640 (8086), bootable from a floppy .IMG and from a hard-disk image under emulation.

## Requirements

- Initial hardware target: [8086] Amstrad PC1640, most likely run under a modern emulator.
- Build host: DOSBox-X (preferred). Boot/test target: 86Box (PC1640 machine); DOSBox-X boot is best-effort.
- Produce a bootable floppy .IMG and also support install/boot from a hard-disk image.
- Use the era toolchain (PLM86, ASM86/RASM86, LINK86/LOC86, GENCMD, GENSYS) where possible; modern equivalents only where an era tool cannot be used, with each exception documented.
- The repo starts private and is intended to become redistributable (owner's decision: the DRI binaries are treated as open source; this is not independently verified, see `docs/research/mpm86-source-and-toolchain.md`).

## Decisions so far

- Licence (2026-11-25): our own work is MIT (`LICENSE`); DRI-derived files and other third-party material keep their own terms (`NOTICE.md`). `README.md` is the general-audience description of the project, its features and limitations; update it when a feature lands or a limitation goes away.
- "Done": a scripted build from a clean checkout yields floppy and HD images that boot to the MP/M-86 prompt on the target and run at least two concurrent user processes.
- Build scripts are Python 3. Vendor source/binaries are fetched into a git-ignored `vendor/` directory with recorded SHA-256 checksums (`python tools/fetch.py` populates and verifies it from `tools/vendor.json`; `docs/NEXT.md` lists what `vendor/` holds).
- DRI's CP/M-86-only tools (ASM86, GENCMD, GENSYS, PIP, MPMLDR, RASM86, LINK86) run under emu2 (emu2-cpm86 fork) in the Docker image `mpm86-cpm86host` (`tools/docker/Dockerfile`); tools come from tsupplis/cpm86-crossdev. emu2 needs a TTY (`docker exec -t`). Replaces the earlier cpm86.exe plan. Fallback: a CP/M-86 image in 86Box. See `docs/research/cpm86-host-provenance.md`.
- Milestones: (1) CP/M-86 host running GENCMD/GENSYS; (2) rebuilt, unmodified MP/M-86 with the stock sample XIOS, covering the kernel, XIOS and a core utility set; (3) PC1640 XIOS booting on 86Box.
- If Intel PLM86 cannot be obtained, use prebuilt kernel modules (CompuPro MP/M 2.1) and rebuild only what we can, documenting each exception.
- Drive letters (owner, 2026-11-27): on the hard-disk system A: and B: are floppies, C: the hard disk and system drive.
- Disks use the pure CP/M-86 format. A custom minimal boot sector loads MPMLDR from reserved sectors, with a partition table entry on the HD image.
- Two-stage boot (boot sector -> MPMLDR -> MPM.SYS). First XIOS is the 8080 model (code and data in the SYSDAT segment). First GENSYS settings: OS at paragraph 1008, 2 consoles, 1 printer, 0x32 (50) ticks/sec, one TPA partition below A0000.
- Source findings: kernel, XIOS, loader and RSPs (disks 1-5) are assembly, so PLM86 is only needed for utilities; GENSYS is not in the source archive and must be obtained as a binary. See `docs/research/mpm862sr-contents.md`.
- GENSYS/GENDEF/GENCMD binaries come from `mpm86-21.zip` (cpm.z80.de, MP/M-86 2.1, `vendor/mpm86-21/D2`); the CompuPro 2.1F copies are damaged (zero-filled code). GENSYS runs under emu2 via `tools/gensys.py` (keys on stdin, not `-s`). See `docs/research/cpm86-host-provenance.md`.
- XIOS v1: BIOS INT 13h for floppy/HD, INT 10h/16h for the single console, timer reprogrammed to 50 Hz, all BIOS calls serialised through one gate. Uses the MP/M-86 XIOS interface; PC hardware code is borrowed from the Concurrent CP/M-86 PC XIOS. Correction from research (`docs/research/pc1640-xios-hardware.md`): the Concurrent CP/M-86 PC XIOS drives the 8272 FDC and 8237 DMA directly and makes no INT 10h/13h/16h calls, so only its tick ISR, PIC/timer setup and XIOS table structure are reusable; its `boot.a86` is a model for our INT 13h boot sector. 50 Hz = 8253 reload 23864 (0x5D38). 86Box: `[8086] Amstrad PC1640`, add controller `st506_xt_wd1002a_wx1` (320h, IRQ5), 20MB drive = 615/4/17, 512-byte sectors.
- `vendor/cpm86-11.td0` (user-supplied CP/M-86 1.1 system disk for the IBM PC, 320K DSDD 8x512) converts with `tools/td0_to_img.py` to `vendor/cpm86-11/cpm86-11.img`; it has a valid CP/M-86 directory (CPM.SYS, GENCMD, GENDEF, PIP, ASM86, ...). It is an optional CP/M-86 host for 86Box.

- Decisions 2026-11-25: drop the 2.1 kernel build path (ADR 0001, `docs/adr/`); the work list is the ticket set in `.scratch/mpm86-rebuild/issues/` (second console and more, printing/output capture, P_CLI investigation and MS-DOS/1.44 MB disk support are on it, the last only after a stable build).
- Status (2026-11-25): milestones 1-2 done; milestone 3 floppy boot works: `tools/build_pc1640.py` builds `build/pc1640/mpm86-pc1640.img`, which boots to `0A>` on the 86Box PC1640 with our XIOS (`xios/`). Details and lessons: `docs/research/pc1640-first-boot.md`. Two concurrent user processes proven on the floppy by an unattended test: build with `--test`, run `python tools/test86.py` (PASS, `tests/CTEST.A86`, CLOCK RSP, 2026-11-25). The all-2.0 set (kernel, XIOS, 22 utilities rebuilt from source with Intel PLM86 via `tools/build_utils.py`, see `docs/research/utilities-rebuild.md`) works on 86Box (the only floppy build; the 2.1 kernel path was removed, ticket 03). Two consoles (Alt-F1/Alt-F2, own screens; ticket 09, `docs/research/consoles.md`). Hard-disk image boots to the prompt (ticket 04, `docs/research/pc1640-first-boot.md`). Unattended HD acceptance test: `python tools/test86.py --hd --suite hdfull --build` (ticket 06). One command from a clean checkout to passing tests: `python tools/rebuild.py` (ticket 08, 2026-11-26). 86Box ROMs are in `vendor/86box-roms`; run via `tools/screenshot.ps1`, `tools/emukey.ps1` (see that doc).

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

Issues are tracked as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.
