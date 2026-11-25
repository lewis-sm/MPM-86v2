# 16: Year 2000 compliant system (quality of life, later)

**What to build:** MP/M-86 stores dates as a day count from 1 Jan 1978 (16-bit), which runs to 2157, but the shipped utilities (TOD, DIR/SDIR date display, file stamps, SET) may show or accept only two-digit years, and our XIOS gets the date from the PC BIOS/RTC. Audit every place that reads, stores, formats or accepts a date and make it correct for 2000 and later (including leap year 2000, and the BIOS century handling on the PC1640 clock). Where a shipped utility is wrong, fix it in the rebuilt source (PLM86) or document the limit.

**Blocked by:** 08 (stable build first)

**Status:** needs-triage

**Priority:** low

- [ ] Audit note in `docs/research/` listing each date-handling component, its current behaviour and the finding
- [ ] TOD shows and sets dates after 1999 correctly; leap day 29 Feb 2000 and 2024 handled
- [ ] File date stamps (if enabled) and DIR/SDIR display correct after 1999
- [ ] An unattended test sets a post-2000 date and checks the result
