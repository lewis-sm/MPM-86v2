# Rebuilding the MP/M-86 2.0 utilities (2026-11-25)

The 2.0 source archive (`vendor/dri-src/x/07..09`) has the utilities as PL/M-86 source only (no binaries except DDT86). `python tools/build_utils.py` builds them with DRI's own recipe (the VAX scripts `07/MPMCMD.CPM`, `08/SMPMCMD.CPM`, `09/SDIRALL.CPM`, `09/MPMSTAT.CPM`), run under emu2 in the Docker image.

## Toolchain
- `PLM86.EXE` V2.7 (1986) from the WinWorld download "Intel PLM Compiler 2.7 for DOS.7z", unpacked to `vendor/plm86-27/` (`zip/PLM86.EXE`, `img/PLM86.LIB`; the 7z contains a zip and a FAT12 floppy image). Used by default (`--plm 27`).
- `asm86`, `link86`, `loc86`, `oh86` and a PL/M-86 V3.1 come from `vendor/cpm86-crossdev/src/inteltools` (Intel DOS tools, retroarchive.org PLM8086Tools.zip).
- DRI `gencmd.cmd` from `vendor/cpm86-crossdev/src/drtools`.
- Intel tools are proprietary abandonware: same licence question as the DRI binaries (see NEXT.md item on licences).

## Pipeline per program
`asm86 mcd.a86` (or `scd.a86` for the separate model) -> `plm86 X.plm optimize(3) debug` -> `link86 mcd.obj,X.obj to X.lnk` -> `loc86 X.lnk od(sm(...)) ad(sm(...)) ss(stack(+32))` -> `oh86 X` (writes X.hex, renamed X.h86) -> `gencmd X [data[b.. m.. x..]]`.
- Mixed code+data (disk 07: abort attach console dir dskreset era eraq ren set show spool sspool tod type, and MPMSTAT command): plain `gencmd`.
- Separate code/data (disk 08: pip ed gencmd gendef stat; disk 09: sdir): `gencmd` needs `data[bNNN mNNN xNNN]`. DRI took the numbers from the LOC86 map by hand (`07/GENSEP.SUB`). `build_utils.py` takes `b` (paragraph where DATS starts, i.e. end of CODE rounded up) from our map, `m` as the larger of our data size and DRI's value, `x` from DRI. GENDEF gets only `b`.
- MPMSTAT.RSP: `rspasm.a86` + `stsrsp.plm`, `loc86 ... od(sm(dats,code,data,const)) ad(sm(dats(0),code(0))) ss(stack(0))`, gencmd output renamed `.rsp`.

## Lessons
- ED does not compile with V2.7 (`LIMIT EXCEEDED: PROGRAM COMPLEXITY`); V3.1 compiles it (`PLM31_ONLY`).
- Run `gencmd` in a clean directory per program. In the shared build directory it fails with a bogus `CHECK SUM ERROR`; also never name the tool copy `gencmd.cmd` (our rebuilt GENCMD overwrote it once). The tool is staged as `dr_gencmd.cmd`.
- DRI's `ASM86` of the startup module reports error 151 (no NAME directive); the object is fine.
- Several files on disk 09 are 128-byte VAX error stubs (`%TYPE-W, error opening ...`): CCB.LIT, MCD.A86, SYSDAT.LIT, GL.PLM, GS.PLM, SD.PLM, GSALL.CPM (GENSYS sources were never saved). `stage()` substitutes disk 07's CCB.LIT and MCD.A86 where they exist.
- LOC86 V2.5 adds a `??LOC86_INITCODE` segment (from the `ss(stack(+32))` control) after the data; gencmd accepts it and the programs run.
- The shipped 2.0 binaries are not in the archive, so byte-identity with DRI's 2.0 utilities cannot be checked; the check is that they run on the 2.0 kernel.

## Result
All 22 programs build: 14 mixed (disk 07), PIP ED GENCMD GENDEF STAT (disk 08), SDIR, MPMSTAT.CMD and MPMSTAT.RSP (disk 09). On the rebuilt 2.0 kernel + our XIOS (`python tools/build_pc1640.py --kernel 20`) in 86Box: DIR, TOD, SHOW, STAT, PIP (copy), SDIR and MPMSTAT (with the rebuilt RSP) all work, and the unattended concurrency test passes (`PASS alen=08 bstart=01 bend=03`). The earlier "2.0 kernel + 2.1 utilities" failures (MPMSTAT "Not Enough Memory", STAT hang) were version mismatch; the matching 2.0 set works. All the other utilities were run on 86Box by the unattended utilities suite (`python tools/test86.py --suite utils`; see ticket 02 and `docs/research/pc1640-first-boot.md`): TYPE, CONSOLE, ERA, ERAQ, REN, SET, PIP, GENDEF, ED, SPOOL, SSPOOL, ATTACH, ABORT and DSKRESET pass. GENCMD (the MP/M one) only reads DRI's own H86 record format, which our Intel OH86 output is not, so it is checked only for running and reporting a missing file.
