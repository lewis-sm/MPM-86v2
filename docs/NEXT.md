# Handoff: where we stopped (2026-11-29)

## State
MP/M-86 2.0, rebuilt from the Digital Research source with our own PC1640 XIOS, boots to the prompt from a 360 KB floppy image (`0A>`) and from a 20 MB hard-disk image (`0C>`; A: and B: are the floppies) under 86Box, runs concurrent processes on two consoles (Alt-F1/Alt-F2), and persists file writes on the hard disk across a reboot. Every claim is backed by an unattended 86Box suite (below). `README.md` is the public description (features, limits); keep it in step with this file.

One command takes a clean checkout to passing tests (`python tools/rebuild.py`, below).

Not done: other machines, the other open tickets in the work list.

## Work list
The work list is the repository's Gitea issues (`docs/agents/issue-tracker.md`); issues 1 to 39 were the markdown tickets, frozen in `docs/tickets-archive/`. The summary below is as of 2026-12-17. Done: 01-09, 10 (up to 16 consoles), 11 (printing), 12 (second P_CLI, explained), 16 (dates after 1999, `docs/research/year-2000.md`), 32 (date from the PC clock), 13 (research), 29 (VT100 and VT52 terminals, `docs/terminal.md`) and 19 (disk image tool; MS-DOS images left out by the owner). In progress: 20 (WordStar edits and saves, `docs/research/wordstar.md`; the SC2 spreadsheet displays and saves, but takes all memory unless patched and its function keys do not work; dBASE is held by 26; two programs working at once is not yet confirmed). Ready now: 14 (needs the owner). 10 (up to 16 consoles) is done: `docs/research/consoles.md`. 32 (the date from the PC clock at boot) is done. 12 (second P_CLI call, 0x20) is explained from the source: MP/M's console ownership. 16-18 and 20-25 are later quality-of-life and platform work. 30 (the distribution disks as images, `docs/distribution-disks.md`) is built in both formats. 31 (PIP's wildcard copy) is fixed: divergence D1 in `docs/divergences.md`. 26 is a known issue put off on purpose (dBASE II and the BDOS file checksum).

## Rebuild (needs Python 3, git, Docker Desktop running, 86Box; developed on Windows)
1. Put the manual download in place: `vendor/Intel PLM Compiler 2.7 for DOS.7z` (WinWorld, needs a browser). `python tools/fetch.py --list` shows every vendor item and where it comes from.
2. `python tools/rebuild.py`. It fetches the rest of `vendor/`, builds the Docker image, rebuilds the stock modules and utilities, installs the applications whose archives are in `vendor/apps`, builds the floppy image (`build/pc1640/mpm86-pc1640.img`) and the hard-disk image (`build/pchd/mpm86-pchd.img`), and runs the `concurrency` and `hdfull` tests; the last line is PASS or FAIL. about 4 minutes; `--full` runs every suite, about 20 minutes. Set `MPM_86BOX` if 86Box is not found.

The steps can be run one at a time (`tools/rebuild.py` lists them in order). Vendor notes: the manifest is `tools/vendor.json` (add an entry per new file, see its `_comment`); optional manual items are the project owner's documents, `cpm86-11.td0` and the CompuPro disk; `--only 86box-src` fetches the 86Box source into `vendor/ref/86box`; `MPM_VENDOR=<dir>` points `fetch.py` at another directory.

**Your disks.** `build/pc1640/mpm86-pc1640.img` and `build/pchd/mpm86-pchd.img` carry all the utilities; the hard disk also gets every installed application (`build/apps/*`, from `tools/install_wordstar.py` and `install_dbase.py`). Building them again keeps the files you saved on them (any user area; `tools/cpmimage.py`) and leaves the old one as `*.previous.img`. A file the build itself supplies is replaced, even if you changed it; a file you deleted comes back. `build.py [--hd] --fresh` starts a clean disk. `check.py` builds into `build/check` and tests use their own images. Close 86Box before building.

**Default contents of the HD image:** one manifest for each machine (`images/pc1640hd-default.json`, `m24hd-default.json`, `at286hd-default.json`), built with `python tools/build.py [--machine NAME] --hd --freshbuild`; `tools/export_userareas.py` copies user areas of an image out to `build/apps` folders (`docs/image-manifest.md`).

**Files on and off an image:** `python tools/cpmdisk.py` (`docs/disk-tool.md`). It holds the one description of each disk format, and the image builders write their files through it.

Run an image by hand: `86Box.exe -P build/86box -R vendor/86box-roms` for the floppy, `-P build/86box-hd` for the hard disk (`rebuild.py` writes a config there if none exists). Boot takes about a minute. Drive it with `tools/run86.ps1` or `tools/emukey.ps1` (`~1`/`~2` send Alt-F1/Alt-F2) and `tools/screenshot.ps1` (PrintWindow of the 86Box window only; never capture the desktop).

## Checks and tests
- `python tools/check.py` (about 15 s, no emulator): tools parse, test and build suites agree, floppy and HD images build. The pre-commit hook runs it (`python tools/check.py --install` once per clone). `--full` builds every suite image.
- 86Box suites, each unattended (the XIOS types the commands itself, results are read back out of the image): `python tools/test86.py --build --suite <name>`, add `--hd` for the hard disk and `--machine m24` for an Olivetti M24 (ticket 21, its date is read from the clock chip: machine profiles in `tools/machines.py`, `docs/machines.md`, `tools/build_m24.py`; notes in `docs/research/olivetti-m24.md`; `fetch.py` fetches its ROMs). `wsshare` and `dbase` fail on both machines (dbase is ticket 26; wsshare is not investigated). `realkeys` and `realkeys16` (ticket 38) press real keys in the 86Box window: attended, leave the keyboard and mouse alone while they run (`docs/machines.md`).
  - floppy: `concurrency` (default, about 90 s), `terminal` (H19 and VT100 codes, replies and keys, `docs/terminal.md`), `consoles` (about 2 min), `consoles16` (all 16 consoles, about 5 min; `docs/research/consoles.md`), `serial`, `parallel` and `noprinter` (printing, `docs/printing.md`), `sysgen` (other system settings, `docs/sysgen.md`), `utils` (every utility, `docs/utilities.md`), `kermit` and `kermit2` (serial file transfer on COM1, and on COM2 with Kermit's timer; `docs/kermit.md`; need the user's Kermit sources; 1200 baud because 86Box delivers received bytes ten times too fast)
  - hard disk: `hddrives` (drive letters, with a test floppy in B:; the floppy and a 600K file are written by `cpmdisk.py`), `hdboot`, `hdfull` (concurrency plus file writes, about 1 min), `hdpersist` (two boots, about 2 min)
  - `wordstar` and `wsshare` (two consoles; `--hd`, not part of `rebuild.py`): run `python tools/install_wordstar.py` first, it needs the owner's WordStar archive
  - `dbase` (`--hd`, needs `tools/install_dbase.py`): fails until ticket 26 is fixed
  - `turbo` (`--hd`): Turbo Pascal's patched copy `TURBOM` on console 0 while console 1 lists the disk; needs the owner's `build/apps/tp3` and `python tools/patch_apps.py tp3`
  - `keydump` (attended, like `realkeys`): presses every key once and lists what the machine's BIOS returns for it (`tests/KEYDUMP.A86`); used to compare keyboards (`docs/research/olivetti-m24.md`)
  - `switch` is a visual-only text for looking at the 86Box window.
- Details of each suite and what it proves: `docs/research/pc1640-first-boot.md` (boot, floppy, HD), `docs/research/consoles.md`, `docs/research/utilities-rebuild.md`.

## Decisions to remember
- The 2.1 kernel build path is dropped (`docs/adr/0001-drop-the-2.1-kernel-path.md`); only GENSYS and GENDEF still come from the 2.1 disks.
- PC1640 floppies: drive A is always 360 KB 5.25" (BIOS limit); 720 KB is drive B only (build with `--drive-b 720`: works on the PC1640 and the M24; the M24 also boots a 720K drive A: with `--drive-a 720`, ticket 34); 1.44 MB waits for the other machines (`docs/research/dos-media-and-1.44mb.md`).
- Licensing: MIT for our own work, DRI-derived files and third-party material keep their terms (`NOTICE.md`, `docs/research/licences.md`). Never publish built images, ROMs, the Intel tools, the 2.1/CompuPro binaries or the manuals.

## Gotchas worth remembering
See the lessons in `docs/research/pc1640-first-boot.md`: CRLF for the CP/M tools, A86 ignores underscores in names, GENDEF `dks` = blocks, 0-based records, private BIOS stack, `emu2 -s` hangs GENSYS so keys go on stdin. Known limits: BP, SI and DI are not preserved across a BDOS call, which breaks some CP/M-86 programs (`docs/research/real-software.md`); a program's second P_CLI call fails with 0x20 when the console has passed to the first program (MP/M behaviour, ticket 12); the hotkey is recognised only from the keyboard IRQ.
