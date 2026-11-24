# Contents of `mpm862sr.zip` (MP/M-86 2.0 source, 11 disks)

Fetched from https://cpm.retropc.se/cpm/download/mpm862sr.zip (SHA-256 `d6659862af4281a0056150bc7c54e7ac7b7961489bd858d678558dcbff0401a3`), unpacked into `vendor/dri-src/x/` (git-ignored). Listing only; nothing was executed.

| Disk | Contents | Language / notes |
| --- | --- | --- |
| 01 | BDOS: `FILE1-4.BDO`, `BDOSIF.BDO`, `DATA.BDO`, `*.DEF`, `BDOS.A86`, prebuilt `BDOS.MPM`, `MKBDOS.SUB` | Assembly (A86 syntax, `a86 bdos` then `gencmd bdos`) |
| 02 | SUP, RTM, MEM, CIO: `*.SUP`, `*.RTM`, `*.MEM`, `CIOIF.CIO`, `SYSDAT.*`, prebuilt `SUP/RTM/MEM/CIO/SYSDAT.MPM` (small), `ALL.SUB` | Assembly. `ALL.SUB` runs `a86`, `gencmd`, rename to `.MPM` |
| 03 | `CHARIO.CIO`, `CONSOLE.CIO`, `IDLE.SUP`, `A86.CPM`, `XREF86.CPM`, `GENCMD.CPM`, `VAX.CPM` | Assembly and cross-tool command files |
| 04 | **XIOS and loader**: `XIOS.A86` (36 KB), `XIOS.MPM`, `LDBIOS.A86`, `LDMPM.A86`, `LDBDOS.A86` and `LBDOS*.A86`, `ROM.A86` (boot ROM), `MPMLDR.CMD`/`.H86`, `SINGLES.DEF`/`.LIB`, `DEBLOCK.LIB`, `MKALL.SUB` | Assembly. This is the stock iSBC 86/12 XIOS we will adapt |
| 05 | RSPs: `TMP`, `ECHO`, `CLOCK` (`.A86` and `.RSP`), `SUBMIT`, `RANDOM` | Assembly |
| 06 | DDT86 (`DDT86.A86`, `DDT86.CMD`), and `ASS86`/`DIS86` PL/M sources | Assembly and PL/M |
| 07 | Utilities: `ABORT`, `ATTACH`, `CONS`, `DIR`, `DSKRST`, `ERA`, `ERAQ`, `REN`, `SET`, `SHOW`, `SPOOL`, `SSPOOL`, `TOD`, `TYPE` (`.PLM`), `*.SUB` scripts for the VAX | PL/M-86 (VAX cross-compile scripts) |
| 08 | `ED`, `GENCMD`, `GENDEF`, `PIP`, `STAT86`, `SCOM` etc. | PL/M-86 |
| 09 | `MPMSTAT` and the `SDIR` directory tool | PL/M-86 |
| 10-11 | ASM86 assembler itself | PL/M-86 |

## What this means

- **The kernel, XIOS, loader and RSPs (disks 1-5) are assembly only.** They need ASM86 (`a86`) and GENCMD, not PL/M-86. PLM86 is needed only for the utilities (DIR, ERA, PIP, ED, STAT, ...) and for rebuilding the tools. The decision Q19 fallback therefore applies only to utilities.
- The kernel `.MPM` modules are already in the archive (prebuilt), so we can compare our rebuilds against them (a useful regression check).
- The build scripts are DRI's own `.SUB` files. They call `a86`, `gencmd`, `xref86` and `vax` (a VAX transfer tool), so we reuse the `a86`/`gencmd` lines and drop the VAX and xref steps.
- **GENSYS is not in the source archive** (no `GENSYS.PLM`; only references to it). We need the binary from a distribution (for example the CompuPro 2.1 image on WinWorld, or the MP/M-86 binary disks). This is a new open item.
- Disk 04 uses `SINGLES.DEF` (the iSBC 204 floppy format), which we replace with PC1640 disk definitions through GENDEF.
