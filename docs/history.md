# Decisions and status log

Moved out of `CLAUDE.md` on 2026-12-17 so that file stays short: dated decisions and status notes, in the order they were made. The current state and the work list are in `docs/NEXT.md` and the Gitea issues (`docs/agents/issue-tracker.md`; the first 39 were markdown tickets, now in `docs/tickets-archive/`); the lasting rules are in `CLAUDE.md`.

- DRI's CP/M-86-only tools (ASM86, GENCMD, GENSYS, PIP, MPMLDR, RASM86, LINK86) run under emu2 (emu2-cpm86 fork) in the Docker image `mpm86-cpm86host` (`tools/docker/Dockerfile`); tools come from tsupplis/cpm86-crossdev. emu2 needs a TTY (`docker exec -t`). Replaces the earlier cpm86.exe plan. Fallback: a CP/M-86 image in 86Box. See `docs/research/cpm86-host-provenance.md`.

- Milestones: (1) CP/M-86 host running GENCMD/GENSYS; (2) rebuilt, unmodified MP/M-86 with the stock sample XIOS, covering the kernel, XIOS and a core utility set; (3) PC1640 XIOS booting on 86Box.

- If Intel PLM86 cannot be obtained, use prebuilt kernel modules (CompuPro MP/M 2.1) and rebuild only what we can, documenting each exception.

- Disks use the pure CP/M-86 format. A custom minimal boot sector loads MPMLDR from reserved sectors, with a partition table entry on the HD image.

- Two-stage boot (boot sector -> MPMLDR -> MPM.SYS). First XIOS is the 8080 model (code and data in the SYSDAT segment). First GENSYS settings: OS at paragraph 1008, 2 consoles, 1 printer, 0x32 (50) ticks/sec, one TPA partition below A0000.

- Source findings: kernel, XIOS, loader and RSPs (disks 1-5) are assembly, so PLM86 is only needed for utilities; GENSYS is not in the source archive and must be obtained as a binary. See `docs/research/mpm862sr-contents.md`.

- GENSYS/GENDEF/GENCMD binaries come from `mpm86-21.zip` (cpm.z80.de, MP/M-86 2.1, `vendor/mpm86-21/D2`); the CompuPro 2.1F copies are damaged (zero-filled code). GENSYS runs under emu2 via `tools/gensys.py` (keys on stdin, not `-s`). See `docs/research/cpm86-host-provenance.md`.

- XIOS v1: BIOS INT 13h for floppy/HD, INT 10h/16h for the single console, timer reprogrammed to 50 Hz, all BIOS calls serialised through one gate. Uses the MP/M-86 XIOS interface; PC hardware code is borrowed from the Concurrent CP/M-86 PC XIOS. Correction from research (`docs/research/pc1640-xios-hardware.md`): the Concurrent CP/M-86 PC XIOS drives the 8272 FDC and 8237 DMA directly and makes no INT 10h/13h/16h calls, so only its tick ISR, PIC/timer setup and XIOS table structure are reusable; its `boot.a86` is a model for our INT 13h boot sector. 50 Hz = 8253 reload 23864 (0x5D38). 86Box: `[8086] Amstrad PC1640`, add controller `st506_xt_wd1002a_wx1` (320h, IRQ5), 20MB drive = 615/4/17, 512-byte sectors.

- `vendor/cpm86-11.td0` (user-supplied CP/M-86 1.1 system disk for the IBM PC, 320K DSDD 8x512) converts with `tools/td0_to_img.py` to `vendor/cpm86-11/cpm86-11.img`; it has a valid CP/M-86 directory (CPM.SYS, GENCMD, GENDEF, PIP, ASM86, ...). It is an optional CP/M-86 host for 86Box.

- Decisions 2026-11-25: drop the 2.1 kernel build path (ADR 0001, `docs/adr/`); the work list is the ticket set (now Gitea issues, same numbers) (second console and more, printing/output capture, P_CLI investigation and MS-DOS/1.44 MB disk support are on it, the last only after a stable build).

- Status (2026-11-25): milestones 1-2 done; milestone 3 floppy boot works: `tools/build_pc1640.py` builds `build/pc1640/mpm86-pc1640.img`, which boots to `0A>` on the 86Box PC1640 with our XIOS (`xios/`). Details and lessons: `docs/research/pc1640-first-boot.md`. Two concurrent user processes proven on the floppy by an unattended test: build with `--test`, run `python tools/test86.py` (PASS, `tests/CTEST.A86`, CLOCK RSP, 2026-11-25). The all-2.0 set (kernel, XIOS, 22 utilities rebuilt from source with Intel PLM86 via `tools/build_utils.py`, see `docs/research/utilities-rebuild.md`) works on 86Box (the only floppy build; the 2.1 kernel path was removed, ticket 03). Two consoles (Alt-F1/Alt-F2, own screens; ticket 09, `docs/research/consoles.md`). Hard-disk image boots to the prompt (ticket 04, `docs/research/pc1640-first-boot.md`). Unattended HD acceptance test: `python tools/test86.py --hd --suite hdfull --build` (ticket 06). One command from a clean checkout to passing tests: `python tools/rebuild.py` (ticket 08, 2026-11-26). 86Box ROMs are in `vendor/86box-roms`; run via `tools/screenshot.ps1`, `tools/emukey.ps1` (see that doc).
- Decision 2026-12-18: `tools/build_pc1640.py` became `tools/build.py` (`--machine NAME`; the old name is gone, and the mentions above predate it), and each machine has its own default manifest in `images/` (`--freshbuild` with no file takes the machine's). The emulator is not a build option: images are the same for every emulator, which `test86.py` chooses with `--emulator`.
