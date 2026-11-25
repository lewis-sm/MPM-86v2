# 13: Research MS-DOS disk images and 1.44 MB floppy support

**What to build:** A written feasibility study: could MP/M-86 on this system read (and write) MS-DOS formatted disk images and disk sizes such as 1.44 MB floppies? Compare a loadable driver or patch against a modified kernel/XIOS, covering the disk parameter limits of MP/M-86 (block sizes, directory size, 1-byte block pointers), FAT access from an 8086 CP/M-style BDOS, how a 1.44 MB geometry fits through the BIOS INT 13h gate, and boot implications. Ends with a recommendation and a rough plan, or a reasoned "not worth it".

**Blocked by:** 08 (only start once the build is stable and the done check passes)

**Status:** done (research; follow-ups proposed)

**Priority:** low (after a stable build)

- [x] The report lists what the DPB/BDOS limits allow for 1.44 MB media in the native format
- [x] The report covers MS-DOS (FAT12) access as a driver/patch versus a kernel change, with the trade-offs
- [x] A recommendation is written down; no code change is part of this ticket

## Comments
- Research done 2026-11-25: `docs/research/dos-media-and-1.44mb.md`. Native 720K/1.44MB is a small XIOS/DEF change (but 1.44MB is not possible on a genuine PC1640 controller; 86Box behaviour unconfirmed, experiment listed). FAT12 inside the OS (BDOS change) is not recommended; do FAT12 in the host image tool (ticket 19). Recommendation awaiting the user's decision: drop 13 from the active list and fold the follow-ups into 19.
- Scope fixed by the owner 2026-11-25: on the PC1640, drive A stays 360K 5.25" (BIOS limit); 720K 3.5" is allowed as drive B only; 1.44 MB and other arrangements wait for the other 86Box machines (tickets 21-23). The report was updated to match.
