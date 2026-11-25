# Handoff: where we stopped (2026-11-24)

## State
Floppy boot works end to end on the 86Box PC1640 (see `docs/research/pc1640-first-boot.md`). Milestones 1-2 done, milestone 3 done for the floppy; two concurrent user processes shown by hand (`tests/CTEST.A86`).

## Rebuild from the current checkout (needs Docker Desktop, Python 3, 86Box)
1. Docker image: `docker build -t mpm86-cpm86host tools/docker` (emu2-cpm86 fork).
2. `vendor/` is git-ignored and not scripted yet (no `tools/fetch`). It currently holds: `dri-src/x/01..11` (from mpm862sr.zip), `cpm86-crossdev` (git clone of tsupplis/cpm86-crossdev, DRI tools in `src/drtools`), `mpm86-21/D1..D3` (from `http://www.cpm.z80.de/download/mpm86-21.zip`, SHA-256 4c7085d4...f263b; site cert expired, use `curl -k`), `86box-roms/machines/pc1640/{40043.v3,40044.v3,40100}` (raw.githubusercontent.com/86Box/roms), `docs/*.pdf`, `text/`, `compupro21/` (damaged GENSYS, kept for reference), `cpm86-11.td0` + `cpm86-11/` (user-supplied CP/M-86 1.1 disk).
3. `python tools/build_stock.py` (rebuilds stock 2.0 modules into `build/stock`), then `python tools/build_pc1640.py [--kernel 20|21]` -> `build/pc1640/mpm86-pc1640.img`.
4. Run: `86Box.exe -P build/86box -R vendor/86box-roms` (config `build/86box/86box.cfg`, floppy path in it). Boot takes about 60 s. Drive it with `tools/run86.ps1` (restart, boot, type, screenshots) or `tools/emukey.ps1 "dir@"` (`@` = Enter) and `tools/screenshot.ps1` (PrintWindow of the 86Box window only; never capture the desktop).

## Not done (suggested order)
1. Concurrency proof: DONE and scripted. `python tools/build_pc1640.py --kernel 21 --test` builds `build/pc1640/mpm86-pc1640-test.img` whose XIOS types `ctest a`, `ctest b`, `ctest c` itself (AUTOTYPE.LIB, 20 s after the timer starts; no keystrokes from the host, no window focus needed). `python tools/test86.py` boots a copy in 86Box, waits for `RESULT.TXT` (written by CTEST C to the floppy), prints it and exits 0 on PASS (last run: `PASS alen=08 bstart=02 bend=04` after 85 s). CTEST A/B sleep 6 s / 2 s, detach the console (C_DETACH 147; the CLI attaches the console to the program it starts, so TMP otherwise waits), leave start/end seconds in CTESTA.RES/CTESTB.RES; C checks that B started and finished while A was running. Notes: alen came out 8 s, not 6 (the CLOCK RSP's seconds run a little slow under emulation; the checks are relative so this does not matter); a program's second P_CLI fails with code 0x20 (not investigated); a second console (`nconsoles` 2) is not implemented; the guest writes files to the floppy through our XIOS WRITE path, so that path is now exercised too. `tools/run86.ps1` / `emukey.ps1` remain for manual poking.
2. Hard-disk image: WD1002A in 86Box (`hdc = st506_xt_wd1002a_wx1`, `hdd_01_parameters = 17, 4, 615, 0, mfm`), partition table entry, HD boot path, HD XIOS driver.
3. Matching 2.0 utilities (PLM86 or PL/M sources in disks 7-11); until then use `--kernel 21` for a usable system.
4. Write `tools/fetch` (download + SHA-256 for everything in `vendor/`), then make the whole flow one command.
5. Replace debug leftovers: `heartbeat equ true` draws at row 0 cols 40-47; the loader prints status/track/record/drive hex on a read error.
6. Licence check before the repo goes public (DRI source, 2.1 binaries, ROMs are not redistributed).

## Gotchas worth remembering
See the lessons list in `pc1640-first-boot.md` (CRLF for CP/M tools, A86 ignores underscores, GENDEF `dks` = blocks, 0-based records, private BIOS stack, `emu2 -s` hangs GENSYS so keys go on stdin).
