# CompuPro MP/M-86 2.1F disks (WinWorld)

Source: WinWorld, "Digital Research MPM-86 2.1 [CompuPro MPM 8-16 V2.1F] (8-inch SSSD).7z" (https://winworldpc.com/product/mp-m/1x), downloaded manually by the owner. Kept at `vendor/compupro21/compupro21.7z`, SHA-256 `9a24be4cefeb0f9cbdcfaef11eaea36840dcde3fffab348a9c217f15a975ee26`. Two ImageDisk (.IMD) images, `mpm21fd1.imd` and `mpm21fd2.imd`, extracted with `tools/imd_extract.py` into `vendor/compupro21/fd1` and `fd2` (git-ignored).

## Disk format (derived from the images)
- Track 0: 26 x 128-byte single-density sectors (boot track). Tracks 1-76: 8 x 1024-byte sectors, physical order.
- Tracks 0-1 are reserved (track 1 holds loader code). The directory starts at track 2, sector 1. Blocks are 2 KB with 16-bit block pointers, 128 directory entries. Verified: extracted GENSYS.CMD has a valid CMD header and the file listings are sane.
- Notable: this layout (1K sectors, 2K blocks) differs from DRI's SINGLES.DEF (26x128 SSSD). It shows MP/M-86 handles such formats through its DPB, which is useful for our PC1640 disk definitions.

## What is on the disks
- **Tools (CMD, CP/M-86):** `GENSYS.CMD` (15,360 bytes), `GENCMD.CMD`, `GENDEF.CMD`, `PIP.CMD`, `DDT86.CMD`, `ED.CMD`, `STAT.CMD`, `SDIR.CMD`, `SET.CMD`, `SHOW.CMD`, `SUBMIT.CMD`, `FORMAT.CMD`, `MFORM.CMD`, `MPMGEN.CMD`, and the MP/M utilities (`DIR`, `ERA`, `ERAQ`, `REN`, `TYPE`, `TOD`, `SPOOL`, `STOPSPLR`, `MPMSTAT`, `ATTACH`, `ABORT`, `CONSOLE`, `DSKRESET`). No ASM86 on these disks (it comes from the crossdev repo).
- **Kernel modules (prebuilt):** `SUP.MPM`, `RTM.MPM`, `MEM.MPM`, `BDOS.MPM` (disk 1), `CIO.MPM`, `SYSDAT.MPM`, `XIOS.MPM` (21 KB) and variants (`XIOS10/20/202.MPM`, `XIOSFLPY.MPM`); RSPs `SHELL.RSP`, `HD.RSP`, `MPMSTAT.RSP`; loader parts `LDMPM.H86`, `LDBDOS.H86`; loaders `MPMLDRFY.85/.86`, `MPMLDRHD.85/.86` (floppy and hard-disk variants); prebuilt `MPM.SYS` (62,976 bytes) and variants.
- This is a CompuPro 2.1 release: the module set differs from the DRI 2.0 source (e.g. `SHELL.RSP` instead of `TMP.RSP`, and a hard-disk loader). Do not mix its modules with the 2.0 source modules without checking compatibility.

## Why it matters
- Provides the missing **GENSYS** (and GENDEF, GENCMD) binaries for our CP/M-86 host.
- Provides prebuilt 2.1 modules that can serve as a known-good reference and a fallback.
- `MPMLDRHD` shows a hard-disk loader exists in 2.1, a useful reference for our HD boot design.
