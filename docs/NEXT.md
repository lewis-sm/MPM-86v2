# Handoff: where we stopped (2026-11-25)

## State
MP/M-86 2.0, rebuilt from the Digital Research source with our own PC1640 XIOS, boots to the `0A>` prompt from a 360 KB floppy image and from a 20 MB hard-disk image under 86Box, runs concurrent processes on two consoles (Alt-F1/Alt-F2), and persists file writes on the hard disk across a reboot. Every claim is backed by an unattended 86Box suite (below). `README.md` is the public description (features, limits); keep it in step with this file.

Not done: the one-command clean-checkout flow (ticket 08), more than two consoles, printing, other machines, everything in tickets 10-24.

## Work list
One ticket per file in `.scratch/mpm86-rebuild/issues/` (01-24). Statuses and blockers are at the top of each file: `grep -H "Status" .scratch/mpm86-rebuild/issues/*.md`. Done: 01-07, 09, and 13 (research). Ready now: 08 (critical path: one command from a clean checkout to passing tests), 10, 11, 12, 15, and 14 (needs the owner). 16-24 are later quality-of-life and platform work, mostly waiting for 08.

## Rebuild from the current checkout (needs Docker Desktop, Python 3, 86Box; developed on Windows)
1. Docker image: `docker build -t mpm86-cpm86host tools/docker` (emu2-cpm86 fork).
2. `python tools/fetch.py` fills `vendor/` (git-ignored) from the manifest `tools/vendor.json`: downloads with SHA-256 checks, the pinned cpm86-crossdev clone, and verifies/unpacks the items that need a browser or come from the project owner. `--list` shows the state, `--required` limits it to what the build needs. Manual items: `vendor/Intel PLM Compiler 2.7 for DOS.7z` (WinWorld, browser download; unpacked automatically to `vendor/plm86-27`), `docs/mpm86sg.pdf`, `cpm86-11.td0` (optional), `compupro21/compupro21.7z` (optional, reference). Optional `86box-src` (`--only 86box-src`) is the 86Box source for reference in `vendor/ref/86box`. To add a vendor file, add an entry to the manifest (see its `_comment`). `MPM_VENDOR=<dir>` points the script at another directory, handy for testing a from-scratch fetch.
3. `python tools/build_stock.py` (rebuilds the stock 2.0 modules into `build/stock`), `python tools/build_utils.py` (rebuilds the 2.0 utilities and MPMSTAT.RSP into `build/utils20`, see `docs/research/utilities-rebuild.md`; needs `vendor/plm86-27`: `tar -xf` unpacks the 7z, the inner zip and FAT12 image need Python), then `python tools/build_pc1640.py` -> `build/pc1640/mpm86-pc1640.img` (floppy) or `python tools/build_pc1640.py --hd` -> `build/pchd/mpm86-pchd.img` (hard disk).
4. Run by hand: `86Box.exe -P build/86box -R vendor/86box-roms` (config `build/86box/86box.cfg`; the hard-disk configuration is described in `docs/research/pc1640-first-boot.md`). Boot takes about a minute. Drive it with `tools/run86.ps1` or `tools/emukey.ps1` (`~1`/`~2` send Alt-F1/Alt-F2) and `tools/screenshot.ps1` (PrintWindow of the 86Box window only; never capture the desktop).

## Checks and tests
- `python tools/check.py` (about 15 s, no emulator): tools parse, test and build suites agree, floppy and HD images build. The pre-commit hook runs it (`python tools/check.py --install` once per clone). `--full` builds every suite image.
- 86Box suites, each unattended (the XIOS types the commands itself, results are read back out of the image): `python tools/test86.py --build --suite <name>`, add `--hd` for the hard disk.
  - floppy: `concurrency` (default, about 90 s), `consoles` (about 2 min), `utils` (every utility, about 3.5 min; GENCMD is only checked for running, ticket 15)
  - hard disk: `hdboot`, `hdfull` (concurrency plus file writes, about 1 min), `hdpersist` (two boots, about 2 min)
  - `switch` is a visual-only text for looking at the 86Box window.
- Details of each suite and what it proves: `docs/research/pc1640-first-boot.md` (boot, floppy, HD), `docs/research/consoles.md`, `docs/research/utilities-rebuild.md`.

## Decisions to remember
- The 2.1 kernel build path is dropped (`docs/adr/0001-drop-the-2.1-kernel-path.md`); only GENSYS and GENDEF still come from the 2.1 disks.
- PC1640 floppies: drive A is always 360 KB 5.25" (BIOS limit); 720 KB is drive B only; 1.44 MB waits for the other machines (`docs/research/dos-media-and-1.44mb.md`).
- Licensing: MIT for our own work, DRI-derived files and third-party material keep their terms (`NOTICE.md`, `docs/research/licences.md`). Never publish built images, ROMs, the Intel tools, the 2.1/CompuPro binaries or the manuals.

## Gotchas worth remembering
See the lessons in `docs/research/pc1640-first-boot.md`: CRLF for the CP/M tools, A86 ignores underscores in names, GENDEF `dks` = blocks, 0-based records, private BIOS stack, `emu2 -s` hangs GENSYS so keys go on stdin. Known bugs: a program's second P_CLI call fails with 0x20 (ticket 12); the hotkey is recognised only from the keyboard IRQ.
