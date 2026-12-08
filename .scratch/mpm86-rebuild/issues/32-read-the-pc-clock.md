# 32: Set the date and time from the PC's clock at boot

**What to build:** Our XIOS never reads the PC's clock, so every boot starts at day 0 (1 January 1978, 00:00:00) until someone runs `TOD`. Read the PC's real-time clock when the system starts and put the date and time into MP/M's time-of-day structure, so the first `TOD` already shows the right date and time. Found in the year 2000 audit (`docs/research/year-2000.md`, ticket 16).

**Where to look:**
- The structure is in SYSDAT at offset 7Eh: a 16-bit day count from 1 January 1978 (day 1), then hour, minute and second as BCD bytes. `CLOCK.RSP` (`05/CLOCK.A86`) keeps it running and adds a day at midnight.
- The PC side is BIOS INT 1Ah: function 02h (time, BCD) and 04h (date, BCD with a century byte). Check that the PC1640's BIOS (and 86Box's model of its clock) supports them; the PC1640 has a real-time clock, but confirm how its century byte behaves.
- The conversion to a day count needs the leap-year rules the DRI code uses (`07/TOD.PLM`, `leap$days`). Keep to its window, 1978 to 2077, or say what happens outside it.
- Where to do it: at boot, in the XIOS init, before the system is running (INT 1Ah is a BIOS call; our BIOS calls are serialised through one gate, see `docs/research/pc1640-first-boot.md`). `CLOCK.RSP` is optional in a system, so the XIOS must write the structure itself and not depend on it.

**Decide:**
- A PC with a dead or unset clock (day count 0 or a date before 1978): leave the structure at day 0 rather than put in a wrong date.
- Whether `TOD` setting the date should also write back to the PC's clock. Not needed for this ticket; note the answer.

**Blocked by:** None (can start immediately); related to 16 (done) and 21 (machine profiles: other PCs differ in clock hardware)

**Status:** needs-triage

**Priority:** low

- [ ] Decision recorded: which BIOS calls, the century handling and the behaviour on an unset clock
- [ ] After boot, `TOD` shows the PC's date and time (within a few seconds), including a date after 1999
- [ ] An unattended test: the 86Box machine clock is set to a known date (for example 29 February 2024) and the test reads the date back
- [ ] `README.md` Dates line and `docs/research/year-2000.md` updated; `docs/divergences.md` updated if the change touches DRI's code (a change in our own XIOS does not)
