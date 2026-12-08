# The MP/M-86 distribution disks, re-created

`tools/build_distdisks.py` makes floppy images holding the files of the two original MP/M-86 2.0 distribution disks, as nearly as this project can. The file lists were supplied by the owner from the original disks.

**The images hold Digital Research programs. Keep them to yourself;** they are built into the git-ignored `build/` folder.

## Make them

```
python tools/build_distdisks.py
```

It needs the downloads (`tools/fetch.py`), `tools/build_stock.py`, `tools/build_utils.py` (so `tools/rebuild.py` covers all three) and Docker. It writes into `build/distdisks` (`--out` for another folder):

| File | What it is |
|---|---|
| `mpm86-dist1-360.img`, `mpm86-dist2-360.img` | Disks 1 and 2 as 360K floppies. This project's MP/M reads them. |
| `mpm86-dist1-320.img`, `mpm86-dist2-320.img` | The same files as IBM PC CP/M-86 320K floppies. This project's MP/M cannot read them ([disk tool](disk-tool.md#cpm-86-320k-disks)). |
| `CONTENTS.txt` | Each file's size, the start of its SHA-256 and its origin. |

None of the images boots: they are data disks, as the file lists name no boot track.

## Where the files come from

| Origin | Files |
|---|---|
| **DRI's own file**, from the 2.0 source archive | Disk 1: `BDOS.MPM`, `CLOCK.RSP`, `DEBLOCK.LIB`, `ECHO.A86`, `ECHO.RSP`, `LDBDOS.H86`, `LDBIOS.A86`, `LDBIOS.H86`, `LDMPM.H86`, `MPMLDR.CMD`, `ROM.A86`, `SINGLES.DEF`, `SINGLES.LIB`, `SYSDAT.LIB`, `SYSTEM.LIB`, `TMP.A86`, `TMP.RSP`, `XIOS.A86`, `XIOS.MPM`. Disk 2: `DDT86.CMD`, `SUBMIT.CMD`. |
| **Built by us from the 2.0 sources** | Disk 1: `CIO.MPM`, `MEM.MPM`, `RTM.MPM`, `SUP.MPM`, `SYSDAT.MPM` (the archive has only truncated copies), `GENDEF.CMD`, `MPMSTAT.RSP`. Disk 2: the other 21 commands. |
| **From MP/M-86 2.1** | `GENSYS.CMD`: its 2.0 sources were never saved. |
| **Generated** | `MPM.SYS`, see below. |

The lists, as supplied, had `LD8DOS.H86` and `LDBlOS`; these are taken to be `LDBDOS.H86` and `LDBIOS`.

## How they differ from the originals

We have no copy of the original disks, so most differences cannot be checked.

- A file we built does the same job as DRI's but is unlikely to be the same byte for byte: the PL/M-86 compiler is a different release, and a few sources are patched for it (`docs/research/utilities-rebuild.md`). The kernel modules can be compared only by their headers.
- `PIP.CMD`, `GENCMD.CMD`, `TOD.CMD`, `SHOW.CMD` and `SDIR.CMD` carry our changes to DRI's source ([divergences](divergences.md)).
- `GENSYS.CMD` is a later release.
- `MPM.SYS` is certainly different. It is for DRI's sample XIOS (Intel SBC 86/12 with the SBC 204 floppy controller), so **it does not run on a PC**. It has GENSYS's own answers (4 consoles, 1 printer, 60 ticks a second, system drive B, temporary drive A, the resident processes CLOCK, ECHO, MPMSTAT and TMP) and four 64K memory partitions from paragraph 2000, which are our choice.
- The order of files in the directory, user areas, attributes and unused space are our own.

## What has been checked

Each image is read back on the PC when it is made. On 2026-12-04 MP/M in 86Box copied every file off both 360K disks and each matched byte for byte; files over 16K were copied by name, because the PIP used then lost data in a wildcard copy (since fixed, ticket 31). The 320K pair has not been tried on any CP/M-86 system.
