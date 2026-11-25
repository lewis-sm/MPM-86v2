# 13: Research MS-DOS disk images and 1.44 MB floppy support

**What to build:** A written feasibility study: could MP/M-86 on this system read (and write) MS-DOS formatted disk images and disk sizes such as 1.44 MB floppies? Compare a loadable driver or patch against a modified kernel/XIOS, covering the disk parameter limits of MP/M-86 (block sizes, directory size, 1-byte block pointers), FAT access from an 8086 CP/M-style BDOS, how a 1.44 MB geometry fits through the BIOS INT 13h gate, and boot implications. Ends with a recommendation and a rough plan, or a reasoned "not worth it".

**Blocked by:** 08 (only start once the build is stable and the done check passes)

**Status:** ready-for-agent

**Priority:** low (after a stable build)

- [ ] The report lists what the DPB/BDOS limits allow for 1.44 MB media in the native format
- [ ] The report covers MS-DOS (FAT12) access as a driver/patch versus a kernel change, with the trade-offs
- [ ] A recommendation is written down; no code change is part of this ticket
