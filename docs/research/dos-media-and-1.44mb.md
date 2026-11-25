# MS-DOS disks and 1.44 MB floppies on MP/M-86 (ticket 13, 2026-11-25)

Question: could this system read and write MS-DOS (FAT12) media and bigger floppies (720 KB, 1.44 MB)? No code was changed for this report. Sources: our own code and docs (cited by path), plus the pages listed at the end. Facts I could not confirm are marked **[U]**.

## Short answer

| Item | Verdict | Effort | Value |
|---|---|---|---|
| 720 KB floppy in the **native** MP/M-86 format, as **drive B only** on the PC1640 | Feasible; mostly a new `diskdef` line and constants, no BDOS change | small (about a day, plus an 86Box check) | useful as a transfer medium |
| 1.44 MB floppy | Not on the PC1640; deferred to the other 86Box machines (tickets 21-23) | n/a here | n/a here |
| MS-DOS (FAT12) files **inside** MP/M-86 via the BDOS | Possible in principle, but a large change to a 1981 BDOS | large (weeks) | low |
| MS-DOS (FAT12) files via the **host-side image tool** (ticket 19) | Easy: existing tools do it on Linux and Windows | small, folded into ticket 19 | high, covers the real need (getting files in and out) |

**PC1640 constraint (from the project owner, 2026-11-25):** drive A must stay a 360K 5.25" drive because of the machine's BIOS; the largest supported floppy is 720K 3.5" and it must be **drive B only**. So on the PC1640 target the boot floppy is always 360K in drive A, and a 720K disk is only ever a data disk in drive B (BIOS drive 1). 1.44 MB and any other drive arrangement wait for the other 86Box machines (tickets 21-23).

Recommendation: do not build in-OS FAT support. Fold "also read/write FAT12 images, and native 360K and 720K images (1.44MB definitions kept for later)" into ticket 19 (host tool), keep a native 720K entry for drive B as an optional follow-up after 08, and drop ticket 13 from the work list once the user agrees.

## 1. Native format at 720 KB (drive B on the PC1640) and 1.44 MB (other machines): what the limits allow

What our code already does (checked in `xios/XIOS.A86`, `xios/PCHD.DEF`, `docs/research/pc1640-first-boot.md`):
- Disks are table driven: `xios/PC360.DEF` / `PCHD.DEF` through GENDEF, plus `bdrv[]` (BIOS drive) and `nhead[]` (heads) per disk, a 16-bit CP/M track number, and `setchs` (XIOS.A86 line 946), which derives cylinder and head from the track. Sectors per track come only from the DPB, so a new geometry needs no new code in `setchs`.
- The HD already proves the "big" DPB shape works under the 2.0 BDOS: 4 KB blocks, 5200 blocks, 16-bit block pointers (DSM above 255), EXM 1, 512 directory entries.
- Boot sector constant: `spt1` (sectors per track plus one) comes from `bootcfg.lib`; the loader must fit in the reserved tracks.

Arithmetic for the new sizes (CP/M "track" = one head of one cylinder, as in our floppy and HD):

| | 360K now | 720K | 1.44MB |
|---|---|---|---|
| Geometry | 40 cyl x 2 x 9 | 80 x 2 x 9 | 80 x 2 x 18 |
| Records per track (SPT in the DPB) | 36 | 36 | 72 |
| Reserved tracks (OFF) | 2 | 2 | 2 (18 KB, room for MPMLDR) |
| Block size | 2K | 2K | 4K (2K also fits) |
| Blocks (DSM+1) | 175 | 355 | 355 (4K), 711 (2K) |
| Block pointers | 8-bit | 16-bit | 16-bit |
| Directory entries | 64 | 256 | 256 |
| `diskdef` shape | existing | `diskdef n,1,36,,2048,355,256,256,2` | `diskdef n,1,72,,4096,355,256,256,2` |

(`diskdef` argument order as in `xios/PC360.DEF`: disk number, skew base, SPT, skew table, block size, blocks, directory entries, check size (equal to the directory entries for a removable disk, 0 for our fixed HD), reserved tracks. Check against GENDEF before use.)

These match community definitions for CP/M-86 on IBM PCs: 1.44 MB with 80 cyl, 18 sectors, 4096-byte blocks, 256 directory entries, 2 boot tracks, DSM 354 ([comp.os.cpm thread](https://groups.google.com/g/comp.os.cpm/c/hGpvLNo_z4A)); and the "144FEAT" formats listed by John Elliott ([CP/M-86 disc formats](https://www.seasip.info/Cpm/cpm86form.html)): 720K DSM 162h with OFF 2, 1.4M ID 90h, SPT 12h (18 sectors), BSH 5, EXM 1, DSM 162h, DRM 0FFh, OFF 2. Those are one data point from the field, not a standard, and Elliott's formats use an "up-and-over" track order on 1.4M; ours would use the interleaved head order we already use, which is our own choice and is fine as long as the image tool agrees.

Limits that do not bite: no 1-byte-pointer problem (16-bit pointers work), directory size (256 entries) is far below the HD's 512, DSM below 65535.

Work needed, in order: (1) a `PC720.DEF` (PC1640: used for B: only) and later a `PC1440.DEF` for the other machines, and the per-medium `drives.lib` values: for the 720K disk `bdrv` = 1 (BIOS drive B), `nhead` 2; the boot sector and MPMLDR stay on the 360K drive A (`spt1` 10), so `bootcfg.lib` does not change on the PC1640; (2) the DPB is selected per drive letter, and the XIOS gives each CP/M drive letter one fixed DPB. On the PC1640 drive A is always 360K, so A: keeps its 360K DPB and B: can simply get the 720K DPB. The one open question is a 360K disk put in a drive B set up as 720K: either accept B: = 720K only, or add media sensing in SELDSK **[U: not designed]**; (3) the 86Box config and an image builder entry in `tools/mkfloppy.py`; (4) tests: the existing `concurrency` and `hdfull` pattern on the new image.

### Hardware limit on the PC1640 (important)
- The project owner states that on the PC1640 drive A must remain a 360K 5.25" drive (BIOS limit) and that the maximum, 720K, works as drive B only. I take this as given; the sources below are consistent with it but do not state the drive-B rule.
- The PC1640's embedded controller is a uPD765A ([Technical Reference Manual contents](https://retroisle.com/amstrad/pcs/OriginalDocs/PC1640_techrefmanual.php)). A DOS Days write-up says the Amstrad's embedded controller does not support high-density drives, and an older Amstrad hobbyist page says the data separator cannot cope with the faster 1.2/1.44 MB data rate ([DOS Days](https://dosdays.co.uk/topics/amstrad_pc1640_pt2.php)). This agrees with our earlier note in `docs/research/mpm86-source-and-toolchain.md`. So **1.44 MB on a genuine PC1640 is not possible**; 720 KB 3.5" (double density, same 250 kbps as 360 KB) as drive B is the supported maximum (owner statement above).
- Whether **86Box** lets the PC1640 machine use a 720K 3.5" drive as the second drive (it should; check the `fdd_02` drive-type setting), and whether it would accept a 1.44 MB drive (not needed for the PC1640 target; that belongs to tickets 21-23), I could not confirm: the 86Box docs index has no floppy page and the source file URL I tried returned 404. A cheap experiment for the PC1640 target: add a second floppy (`fdd_02`) as a 3.5" 720K drive with a 720K image in `build/86box/86box.cfg`, keep `fdd_01` as 360K, and check that the XIOS reads it as BIOS drive 1. 1.44 MB is for the other machines: an AT-class machine whose controller does 500 kbps, which means another XIOS variant (tickets 21-23, and ticket 18's scope question).

## 2. MS-DOS (FAT12) access: options

### What the later DRI systems did
CP/M-86 with BDOS 3.3 and later (DOS Plus), and Concurrent CP/M 3.1 and later, let programs use DOS-formatted discs through ordinary BDOS calls ([The FAT filesystem in 16-bit CP/M-86](https://seasip.info/Cpm/dosplus_fat.html)). The interface, from that page:
- The XIOS returns an *extended* DPB for a DOS disc: a header (flag -1 for FAT12, -2 for FAT16; number of FATs; sectors per FAT; clusters; bytes per cluster; first FAT sector) followed by a normal DPB (EXM 0, DSM = clusters - 1, DRM = root entries - 1, AL0/AL1 unused, OFF = reserved tracks). CCP/M-86 3.1 supports FAT12 only.
- The BDOS does the FAT work: the root directory is shown as CP/M directory entries; subdirectories use FCB functions with bit 7 of the drive byte set; "block" numbers in the extended FCB are cluster numbers with the top bit set; file dates are the DOS ones.
- Programs detect a DOS disc by Search First with a `?` FCB: a DOS disc returns a label entry with byte 0Fh equal to 80h.

### Options for us
- **A. Host tool only (recommended).** Do all FAT work on the host: mtools (Linux, and Windows builds exist), or a small Python FAT12 reader/writer, as part of ticket 19. Files get into and out of MP/M images and into FAT images without touching the OS. Cost: none in the OS. Limit: no FAT disks seen from inside MP/M-86.
- **B. In-OS utility (a "PCDOS/COPY"-style program).** A program that reads FAT12 sectors and copies files to and from an MP/M drive. MP/M-86 has a direct BIOS call: the BDOS table lists function 50 (`vendor/dri-src/x/01/FILE4.BDO` line 982 only returns) and the supervisor has `callbios_entry` ("Direct BIOS call", `vendor/dri-src/x/02/SYSFUNC.SUP`), so a program can call XIOS READ/WRITE and SELDSK directly **[U: not exercised by us yet; the calling convention must be read from the source]**. The program must keep MP/M's multi-process rules (it could clash with the BDOS on the same drive; use a drive letter the BDOS never touches, e.g. a second drive entry for the floppy marked as raw). Cost: medium (an assembly or PL/M-86 program of about 1-2k lines for read, FAT walk, 8.3 name mapping, text/binary copy), no kernel change. Writes (FAT allocation, directory update) are the hard half; read-only is a few days.
- **C. FAT in the BDOS (the DOS Plus way).** Add an EDPB-aware path in `FILE1-4.BDO` (about 4000 lines, assembly) so FAT drives look like CP/M drives, plus the XIOS EDPB return. Needs: cluster-to-record mapping, FAT12 allocation, 8.3 to CP/M name mapping, the root directory as a directory image, and subdirectory semantics, all re-entrant for MP/M's concurrent processes and file locking (MP/M BDOS has per-process open-file tables, locks and password modes that FAT has no concept of). The only DRI donor code is the CCP/M-86 3.1 BDOS (sources are in the SEPPDROID repo, `docs/research/ref-seppdroid-repo.md`), but that is a different kernel (single address space model, different file-lock design), so it would be a port, not a copy, and its licence status is the same grey area as the rest of DRI material. Cost: large; risk of data-corruption bugs in a kernel module; no verified route to testing short of a lot of host-side image checking.
- **D. XIOS-level translation layer** (present a FAT volume to the BDOS as a synthesized CP/M volume). Works read-only at best (directory synthesized, files read through a cluster map); writes need to invent CP/M allocation vectors for FAT clusters. Rejected: complicated for what B gives more simply.

### Boot implications
None for data disks. A FAT boot disk is out of scope: the MP/M boot sector (`xios/BOOT.A86`) is our own and has no BPB; the PC1640 BIOS boots our sector as it is, so a FAT volume would need a BPB in sector 0 that also contains our loader code, and a loader that finds MPMLDR in the FAT. Possible for a floppy (reserved sectors hold MPMLDR, as DOS does for its boot files) but there is no reason to do it **[U: not tested]**.

## 3. Recommendation and rough plan

1. Do not do option C (or D). The cost and the corruption risk are out of proportion to the benefit; the need ("get files in") is met by the host tool.
2. Extend ticket 19 (image tool): support FAT12 images and native 720K/1.44MB MP/M images (diskdefs above), on Linux and Windows. Choose between wrapping cpmtools/mtools and generalising our Python; either way the 1.44 MB definition above can be checked against cpmtools' `diskdefs` ([diskdefs man page](https://manpages.debian.org/trixie/cpmtools/diskdefs.5.en.html); the community entry in the thread above uses `seclen 512, tracks 160, sectrk 18, blocksize 4096, maxdir 256, skew 1, boottrk 2, os 3`).
3. Optional, after 08: add a 720 KB drive-B definition and a test (second floppy in 86Box, `fdd_02`, 720K), with A: still the 360K boot floppy (or the HD). 1.44 MB waits for the other machines (tickets 21-23).
4. Optional, much later and only if a real need appears: option B, read-only first.
5. Ticket 13 itself can be closed as done (research) and removed from the active list, with 2-4 recorded as the follow-up.

## Sources
- John Elliott, [The FAT filesystem in 16-bit CP/M-86](https://seasip.info/Cpm/dosplus_fat.html) (16 Jul 2005): EDPB layout, BDOS 3.3 / CCP/M 3.1, detection.
- John Elliott, [CP/M-86 disc formats](https://www.seasip.info/Cpm/cpm86form.html): 720K and 1.4M DPB tables.
- [comp.os.cpm thread](https://groups.google.com/g/comp.os.cpm/c/hGpvLNo_z4A) (Mar 2022): 1.44 MB CP/M-86 definition and cpmtools stanza.
- [cpmtools diskdefs(5)](https://manpages.debian.org/trixie/cpmtools/diskdefs.5.en.html).
- [DOS Days, Amstrad PC1640 part 2](https://dosdays.co.uk/topics/amstrad_pc1640_pt2.php) and [PC1640 technical manual](https://retroisle.com/amstrad/pcs/OriginalDocs/PC1640_techrefmanual.php): floppy controller limits. Both read via search snippets only; the manual itself was not opened.
- Local: `xios/XIOS.A86`, `xios/PCHD.DEF`, `xios/PC360.DEF`, `vendor/dri-src/x/01/FILE4.BDO`, `vendor/dri-src/x/02/SYSFUNC.SUP`.
