# Reference repository: SEPPDROID/Digital-Research-Source-Code (checked 2026-11-25)

https://github.com/SEPPDROID/Digital-Research-Source-Code (8482 files; a collection of DRI material, no licence file in the repo; the DRI permissions in `docs/research/licences.md` are the basis for any reuse).

## Relevant parts
- `MPM OPERATING SYSTEMS/MPM-86/MPM-86 2.0 SOURCES` (334 files): the same source set as our `vendor/dri-src/mpm862sr.zip` (not compared file by file).
- `MPM OPERATING SYSTEMS/MPM-86/MISC DRI DISKS/01..25`: 25 in-house DRI disks, many MP/M-86 development disks. The README says disk 14 is a serialized master MP/M-86 2.0 disk (M86-000-00001). It holds GENSYS/GENDEF/LDBDOS/LDBIOS/LDMPM `.H86` files. Disks 12, 14, 20 carry the same set; disks 07, 13, 24 have GENCMD. Disk images are `.TD0` (our `tools/td0_to_img.py` reads those).
- `.../MISC DRI DISKS/04/CVTH86.CMD` (8832 bytes, SHA-256 e102639c...688c): usage `cvth86 filename`, messages "bad checksum", "bad global address data", "bad global symbol". Probably converts DRI H86 files to another form (the reverse of what we need); untested. We need Intel hex (OH86) -> DRI H86 for the MP/M GENCMD (ticket 02 limitation).
- `CPM OPERATING SYSTEMS/CPM 86/CONCURRENT/CCPM-86 2.0 SOURCE` and `3.1 SOURCE`: Concurrent CP/M-86 sources (PL/M commands, kernel); useful as a cross-check for the utilities and for the XIOS.
- `ASSEMBLY & COMPILE TOOLS/PLM VAX COMPILER` (Fortran sources of DRI's VAX PL/M-86 compiler `plmvax`, `util86`): the origin of the H86 format; the `h86` tool source may be there (not checked). `PLM COMPILER` is the PL/M-80 compiler (not 8086).
- `CPM OPERATING SYSTEMS/CPM 86/86DEV`: CP/M-86 dev kit for DOS (`CPM.EXE`, ASM86, GENCMD, PCBIOS.A86).

## Possible follow-ups
- Look in `util86` for the VAX `h86` source to write a converter for the MP/M GENCMD.
- Compare disk 14 against our `mpm86-21` binaries and our rebuilt modules.
- Not added to `tools/vendor.json` (nothing needed yet); a local copy of CVTH86.CMD is in `vendor/ref-seppdroid/` (git-ignored).
