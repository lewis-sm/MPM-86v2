# 32: Set the date and time from the PC's clock at boot

**What to build:** Our XIOS never reads the PC's clock, so every boot starts at the date stored in the system file (25 September 1981, 12:00:00) until someone runs `TOD`. Read the PC's real-time clock when the system starts and put the date and time into MP/M's time-of-day structure, so the first `TOD` already shows the right date and time. Found in the year 2000 audit (`docs/research/year-2000.md`, ticket 16).

**Where to look:**
- The structure is in SYSDAT at offset 7Eh: a 16-bit day count from 1 January 1978 (day 1), then hour, minute and second as BCD bytes. `CLOCK.RSP` (`05/CLOCK.A86`) keeps it running and adds a day at midnight.
- The PC side is BIOS INT 1Ah: function 02h (time, BCD) and 04h (date, BCD with a century byte). Check that the PC1640's BIOS (and 86Box's model of its clock) supports them; the PC1640 has a real-time clock, but confirm how its century byte behaves.
- The conversion to a day count needs the leap-year rules the DRI code uses (`07/TOD.PLM`, `leap$days`). Keep to its window, 1978 to 2077, or say what happens outside it.
- Where to do it: at boot, in the XIOS init, before the system is running (INT 1Ah is a BIOS call; our BIOS calls are serialised through one gate, see `docs/research/pc1640-first-boot.md`). `CLOCK.RSP` is optional in a system, so the XIOS must write the structure itself and not depend on it.

**Decide:**
- A PC with a dead or unset clock (day count 0 or a date before 1978): leave the structure at day 0 rather than put in a wrong date.
- Whether `TOD` setting the date should also write back to the PC's clock. Not needed for this ticket; note the answer.

**Blocked by:** None (can start immediately); related to 16 (done) and 21 (machine profiles: other PCs differ in clock hardware)

**Status:** done (2026-12-17)

**Priority:** low

- [x] Decision recorded: INT 1Ah functions 4 and 2; the century comes in the year word; a failed call or a date outside 1978 to 2077 leaves the system file's stored date (`docs/research/year-2000.md`)
- [x] After boot, `TOD` shows the PC's date and time, including a date after 1999 (the current date, 2026)
- [x] An unattended test with a chosen date: `test86.py --machine m24 --hd --suite hdfull --date 2024-02-29` (2026-12-17; also 2028-02-29, 2031-12-31, 2025-03-01 pass). Only on the M24: its clock chip is set through 86Box's NVR file with `time_sync = disabled`. The PC1640 takes its date from the BIOS and was not given a chosen date
- [x] `README.md` Dates line and `docs/research/year-2000.md` updated; `docs/divergences.md` needs no change (our own XIOS)

## Comments

- 2026-12-09: the leap-day and month branches of the conversion (`pcclock`) were checked by reading only. A way to run them: 86Box's `time_sync = disabled` plus a set NVR, or a host-side model of the routine.
