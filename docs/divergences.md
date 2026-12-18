# Where we differ from DRI's MP/M-86 2.0

This is the one list of the places where what you run differs from Digital Research's MP/M-86 2.0, and why. **Update it in the same commit as any such change.**

The downloaded source (`vendor/dri-src`) is never edited. A change to a DRI source is made to the copy that is compiled (under `build/`).

## Changes to DRI's source code

Each has a number. The compiled copy marks it with `MPM86-REBUILD CHANGE Dn` comments naming the original file and line; the change itself is in `SOURCE_FIXES` in `tools/build_utils.py`. `tools/check.py` fails if a number used there is missing from this table. Line numbers are those of the downloaded file.

| No. | Source (2.0, disk / file) | What DRI's code does | What ours does | Why |
|---|---|---|---|---|
| **D1** | 08 `PIP.PLM`, `MULTCOPY`, after line 1593 | For a wildcard copy, takes the extent number from the directory search and resets it for the destination only | Resets it for the source too (`source.fcb(12) = 0`) | Every file over 16K lost its first 16K, with no error ([ticket 31](../.scratch/mpm86-rebuild/issues/31-pip-wildcard-truncates-files.md)) |
| **D2** | 08 `PIP.PLM`, line 1241 | Reads two hex digits inside one expression (`[H]` option) | Reads the first, then the second | PL/M-86 does not fix the order; our compiler takes the second first, and good files were reported as errors |
| **D3** | 08 `GENCMD.PLM`, lines 458, 471, 533, 612 | The same, for hex digits and for pairs of bytes | Reads them in order | GENCMD wrote empty `.CMD` files |
| **D4** | 07 `TOD.PLM` and `SHOW.PLM`, `SET$DATE$TIME`, `year = scan$delimiter('/',base$year,99)` | Accepts the years 78 to 99 only | Accepts 00 to 99; 00 to 77 mean 2000 to 2077 | `TOD` could not set a date after 1999 ([year 2000](research/year-2000.md)) |
| **D5** | 07 `TOD.PLM` and `SHOW.PLM`, 09 `TIMEST.PLM` (SDIR), `EMIT$DATE$TIME`, `emit$bin$pair(year)` | Shows the year (78 to 177 inside) as two digits, so 2000 would show as `100` | Shows the last two digits (`mod 100`) | Dates after 1999 were shown wrongly |

**About D1.** The fault needs a disk whose directory entry covers more than 16K of a file. Ours cover 32K (floppy and hard disk), which this project is keeping. With 16K an entry DRI's code would be correct. We do not have DRI's released 2.0 `PIP.CMD`, so we do not know whether it behaved like this source. By its origin it is DRI's own code, not something our build or our XIOS brought in.

## Differences in how it is built

| What | Difference | Details |
|---|---|---|
| Compiler | PL/M-86 V2.7 (V3.1 for `ED`), not DRI's release, so the binaries are not the same byte for byte | [utilities rebuild](research/utilities-rebuild.md) |
| Assembling and linking | DRI's CP/M-86 tools under an emulator on the PC, with our scripts in place of DRI's VAX ones. `GENCMD` data sizes are worked out from our link maps | the same |
| Preparing sources | In the compiled copy: DOS line endings, text cut at the end-of-file mark, `$date` lines and ISIS drive names removed. No change to the code | `tools/build_utils.py` (`stage`, `tidy`) |
| Missing source files | Some files on source disk 09 are error messages saved in place of the file; disk 07's copies of two of them are used | [utilities rebuild](research/utilities-rebuild.md) |
| `GENSYS` | DRI's from MP/M-86 **2.1**, run on the PC; its 2.0 source was never saved | [system settings](sysgen.md) |
| Boot | Our own boot sector loads DRI's loader from the reserved tracks | [first boot](research/pc1640-first-boot.md) |

## What is ours, not DRI's

| What | Relation to DRI's | Details |
|---|---|---|
| XIOS and loader BIOS (`xios/`) | Written for the Amstrad PC1640, starting from DRI's sample for an Intel board | [notices](../NOTICE.md) |
| Terminals | H19/VT52 or VT100 on each console, and a `TERM` command | [terminals](terminal.md) |
| Status line | A resident process `STATUS` (`xios/STATUS.A86`) writes each console's line (console, user, printer, drive) into an XIOS buffer, and the XIOS paints the lines that changed into row 25 of the console's screen. On by default (`statusline` in the [system settings](sysgen.md)); the kernel is not changed. Row 25 is then not available to programs, and `STATUS` is added to the resident processes | [status line](research/status-line-rsp.md) |
| `GENSYS` and `MPMLDR` commands on the disks | Short programs that only say the PC build does their work | [utilities](utilities.md) |
| File attributes | Our disk images carry the programs in user area 0 as system and read-only files, so they run from every user area (`DIR` does not list them; `SDIR` does). DRI's disks do not say. | `tools/build.py` |
| Disk formats | 360K floppy and 20 MB hard disk, 32K of a file for each directory entry, drives A: and B: floppies and C: the hard disk; 720K, 1.2 MB and 1.44 MB floppies as drive A: or B: of a build for a machine that takes them ([machines](machines.md)) | [disk tool](disk-tool.md#disk-formats) |

## What is unchanged

The kernel (BDOS, supervisor, dispatcher, memory and character modules) is built from DRI's source with no change to the code. `BDOS.MPM` comes out byte for byte the same as DRI's file; the others cannot be compared fully, as the source archive holds only truncated copies.

The re-created [distribution disks](distribution-disks.md) carry our changed `PIP.CMD`, `GENCMD.CMD`, `TOD.CMD`, `SHOW.CMD` and `SDIR.CMD`.
