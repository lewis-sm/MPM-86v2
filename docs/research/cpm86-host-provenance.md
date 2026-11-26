# CP/M-86 host: provenance and smoke test

## Tools
- **emu2 (emu2-cpm86 fork)**: https://github.com/johnsonjh/emu2-cpm86, built in `tools/docker/Dockerfile` (Alpine 3.20, `build-base`, `git`), commit `c49b535c2a69686eb6c2006e30dbded468960198` (as cloned on 2026-11-23, recorded from the image's `/EMU2_COMMIT`). Image tag: `mpm86-cpm86host`. The Dockerfile pins that commit.
- **DRI tools** (`asm86.cmd`, `gencmd.cmd`, `pip.cmd`, `ddt86.cmd`, `link86`, `rasm86`) and **Intel tools** (`plm86.exe`, `asm86.exe`, `loc86.exe`, `oh86.exe`): taken from https://github.com/tsupplis/cpm86-crossdev (`src/drtools`, `src/inteltools`; MIT for the repo; DRI tools carry a DRI licence letter, see `src/drtools/LICENSE.md`). Cloned to `vendor/cpm86-crossdev` (git-ignored).
- The crossdev project's `bin/cpm86` (cpm86.exe) is marked obsolete by its author; we use `emu2` directly.

## Smoke test (2026-11-23)
- `asm86 ROM` on `04/ROM.A86` from `mpm862sr.zip`: 0 errors, produced `rom.h86` (1536 bytes), `rom.lst`, `rom.sym`.
- `gencmd ROM 8080`: "BYTES READ 022D, RECORDS WRITTEN 06", produced a 768-byte `rom.cmd`.
- Ran in a container with files copied in using `docker cp`. The project directory is on a mapped network drive, so avoid bind mounts for now.

## Gotchas
- **emu2 needs a TTY.** Without `docker exec -t`, emu2 prints `error in init_keyboard ... open TTY` and the assembler output is truncated (the `.h86` file came out as 0 bytes). The build scripts must always allocate a pseudo-TTY (`docker run -t` / `docker exec -t`).
- In Git Bash on Windows set `MSYS_NO_PATHCONV=1` so container paths such as `/work` are not rewritten.
- emu2 resolves files relative to `EMU2_DRIVE_D`; the DRI tools are `.cmd` files started by `emu2 /work/<tool>.cmd`.
- `asm86` has no useful exit code; scan its output for `NUMBER OF ERRORS: 0` (the crossdev wrapper does something similar).

## Still missing
- GENSYS (not in the source archive or the crossdev repo): needs the CompuPro MP/M-86 2.1 image from WinWorld, to be downloaded manually to `vendor/docs/`.

## GENSYS under emu2: FAILED (2026-11-23)
- Ran CompuPro 2.1F `GENSYS.CMD` (`vendor/compupro21/fd1/u0`, SHA-256 `fe875d70d515a7027968fdda37641aac41813ab6ed6e38f995281b62590cedf1`) with the fd2 `*.MPM`/`*.RSP` modules in `/work`, using an `emu2 -s` keystroke script.
- Result: `emu2: error, divide overflow at cs:ip = 0098:2783` before any banner is printed. Only one traced call before the crash: BDOS function 0x1A (set DMA).
- Not fixed by `-c 8086`, `-m 128/256/512`, `EMU2_CPM_VER=1.1/2.2/3.1`, or `EMU2_CPM_DISK=1k/2k`.
- With `-D` (memory filled with 0xFF) the program does not divide-fault but runs wild and dumps memory, so GENSYS is not executing as intended. It likely depends on state that real CP/M-86 or MP/M-86 provides, or on an emulator behaviour emu2 lacks.
- Ideas, in order: (1) run GENSYS on real CP/M-86 booted in 86Box (CP/M-86 images are in https://github.com/tsupplis/cpm86-kernel); (2) disassemble GENSYS around the fault to see what it expects; (3) try the DRI 2.0 GENSYS if one can be found.

## GENSYS investigation, continued (2026-11-23)
- A CPU trace (`EMU2_DEBUG=cpu`) shows GENSYS (disk 2 copy) calls `CALL 2489` at 0098:1BC5 and the target is all zeros, so the CPU executes `ADD [BX+SI],AL` until it reaches a stray instruction and faults. The fault is a symptom: the code at 0x2489 is missing from the file image.
- The disk 1 copy of `GENSYS.CMD` differs from the disk 2 copy (984 bytes) and fails at the same address. Both contain large zero runs (about 46-51% of the file); the disk 1 copy has a zero run from file offset 0x2000 to 0x27e7, covering 0x2489.
- The IMD images contain 73 sectors stored as "compressed" (uniform fill). Several CompuPro `.CMD` files contain far more zeros on disk 2 than the same-named files on disk 1 (e.g. `MPMGEN` 0.64 vs 0.16, `SUBMIT` 0.62 vs 0.29), and disk 2's `GENCMD.CMD` fails to load in emu2 ("error loading CP/M-86 CMD file"). So the disk 2 tool binaries, and possibly disk 1's, are damaged in the images, or my extraction mishandles some sectors.
- The disk format assumptions I used (8 x 1K sectors/track, physical order, 2K blocks, 16-bit pointers, directory at track 2) give valid CMD headers and plausible directories, and I could not find an interleave that does better, but I have not proved the extraction is right.
- The loose `vendor/GENSYS.CMD` (headerless, of unknown origin) is a different build and cannot be loaded as is.
- Conclusion: **we do not yet have a working GENSYS.** The CompuPro `.MPM` modules and `MPM.SYS` have not been verified either.

## GENSYS WORKING (2026-11-23): mpm86-21.zip from cpm.z80.de
- Source: `http://www.cpm.z80.de/download/mpm86-21.zip` (SHA-256 `4c7085d4...f263b`; the site's TLS certificate has expired, so fetched with `curl -k`; page `binary.html`; `sources.html` is 404). Three disks D1-D3 of MP/M-86 2.1 binaries, extracted to `vendor/mpm86-21/`.
- `D1/GENSYS.CMD` is byte-identical to the user's loose `vendor/GENSYS.CMD` (no CMD header, unusable). **`D2/GENSYS.CMD` (SHA-256 `83de1d95...4845`) has a valid header and runs.** It has big zero runs but they are not on the executed path.
- Run with the `.MPM`/`.RSP` modules in cwd (`XIOS.MPM` = copy of `XIOS20.MPM`): `docker run -t -v <dir>:/work -w /work mpm86-cpm86host sh -c 'emu2 GENSYS.CMD < keys.txt'`. **Keys must go on stdin; `emu2 -s` does not feed GENSYS's console buffer read (BDOS 0Ah) and hangs at the first prompt.** keys.txt: `Y\r`, many `\r`, `FFFF\r`, more `\r`.
- Result with all defaults: "Operating System Begins At Paragraph 800 Ends At 1968 ** GENSYS DONE **", MPM.SYS 71552 bytes. Milestone 1 reached for GENSYS. Still to do: validate output against a known-good MPM.SYS, then script it (Python wrapper) with our settings (1008, 2 consoles, 0x32 ticks, partition).

## tools/gensys.py (2026-11-23)
- `python tools/gensys.py --modules vendor/mpm86-21/D2 --xios vendor/mpm86-21/D2/XIOS20.MPM --partition 3000:5000 --out build/MPM.SYS` runs GENSYS in a throwaway container (docker create/cp/start, stdin keys) with our answers (OS 1008, 2 consoles, 1 printer, 0x32 ticks). Result: "OS Begins At Paragraph 1008 Ends At 1F2D", 62208 bytes.
- Validation against the shipped D2 `MPM.SYS` (settings unknown, so not byte-identical): header is a valid CMD (code group A-base 0x1008, data group 0x15A7); SUP, RTM, MEM, CIO, BDOS and XIOS code sit at identical file offsets (128, 5216, 8704, 11408, 13664, 16) in both. SYSDAT differs as expected (GENSYS patches it with the answers).
- Note: the first line of the keys is the "Delete old MPM.SYS" answer; the prompt order is in `answers()` in the script.

## Milestone 2 result: stock rebuild (2026-11-23)
`python tools/build_stock.py` rebuilds from `vendor/dri-src/x/{01,02,04,05}` (ASM86 + GENCMD + PIP under emu2) and compares with the shipped binaries. Kernel modules need include files from disk 03 (`EXTRA` table in the script). All assemble with 0 errors.
- **Byte-identical to the shipped 2.0 files:** BDOS.MPM, XIOS.MPM (stock sample XIOS), LDMPM/LDBDOS/LDBIOS/MPMLDR.H86, TMP.RSP, ECHO.RSP, CLOCK.RSP, SUBMIT.CMD, RANDOM.CMD.
- **MPMLDR.CMD:** 1 byte differs (offset 0xF8B: shipped 0xE5 CP/M filler, ours 0x00): uninitialised padding in the shipped file, benign.
- **SUP/RTM/MEM/CIO/SYSDAT:** the `.MPM` files in the source archive are stubs (256-1792 bytes), so there is no 2.0 reference. They assemble cleanly (sizes 4608/3584/2432/2304/4352) and differ from the 2.1 binaries as expected (2.1 is a different build). Functional check: GENSYS accepts our modules with the stock XIOS and TMP.RSP and writes a 32768-byte MPM.SYS ("OS begins 1008 ends 17FF"). Note GENSYS 2.1 with 2.0 modules picked up the 2.0 SYSDAT defaults; not yet booted.
- **Open:** ECHO/CLOCK are not in GENSYS's RSP list for TMP-only runs; boot of this MPM.SYS on a stock-compatible machine not tested (no stock hardware target; the PC1640 XIOS is milestone 3).
