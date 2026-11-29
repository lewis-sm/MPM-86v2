# Host tools for CP/M disk images (ticket 19), 2026-11-29

Question: adopt an existing tool for our MP/M-86 images, or extend our own scripts?

**Decision: our own `tools/cpmdisk.py`, with cpmtools as an optional second opinion (`tools/diskdefs`).**

## cpmtools
- Version 2.23 on the [upstream page](http://www.moria.de/~michael/cpmtools/) (no release date shown); Debian ships 2.23-7.
- GPL version 3 or later; Windows port credited to John Elliott ([cpmcp(1)](https://manpages.debian.org/trixie/cpmtools/cpmcp.1.en.html)). The upstream page speaks only of POSIX systems and offers no Windows binaries.
- Disks are described in a `diskdefs` file; block pointer width follows from the capacity ([diskdefs(5)](https://manpages.debian.org/trixie/cpmtools/diskdefs.5.en.html), [cpm(5)](https://manpages.debian.org/trixie/cpmtools/cpm.5.en.html)). No keyword sets the number of blocks directly.

Other tools turned up by a web search (a Windows `cpmfs`, a personal Python `disktool.py`, the CIFE graphical browser) were not examined.

## Why our own
- Works on Windows and Linux with the Python the project already needs; nothing else to install or build.
- The image builders can write their files through the same code, so there is one description of each format.
- It sets MP/M's shared-file attributes while copying and refuses to write to a damaged directory.
- cpmtools counts 5219 blocks on our hard disk (it uses the whole partition), MP/M's volume has 5200.

## How it was checked
| Check | Result |
|---|---|
| Images from the builders before and after they used the shared writer | byte for byte identical (fixed inputs, floppy and hard disk) |
| cpmtools 2.23-7 (Linux container): reads what `cpmdisk` wrote, `cpmdisk` reads what `cpmcp` wrote; all three formats, user areas 0 and 3, a 700,000-byte file on `hd`; `fsck.cpm` | no differences, no fsck complaints |
| MP/M-86 in 86Box (`test86.py --hd --suite hddrives`): floppy and a hard-disk file written by `cpmdisk`; user area 1, a two-entry file, a 600K file copied and compared | pass |
| `check.py` (every commit): write, read back, delete, replace, full disk, hole in a random-access file | pass on Windows and Linux |

The old hard-disk builder wrote wrong directory entries for a file over 512K (the extent number's high bits belong in byte 14). No file on our images was that big; the shared writer handles it.

720K images agree with cpmtools only: the XIOS has no 720K definition yet.
