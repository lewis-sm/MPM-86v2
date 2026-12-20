# 10: More than two consoles

**What to build:** Support for three or more consoles, if the findings from ticket 09 show it can be done with confidence. Includes the options considered (video pages on the single screen, serial-port consoles) and the choice made. If the findings say it is not worth it, this ticket is closed with the reasons.

**Blocked by:** 09

**Status:** done (2026-12-09)

**Priority:** low (decide after 09)

- [x] Decision recorded: built, for up to 16 consoles (the most the User's Guide recommends); video pages on the one screen, with screens in RAM above 8 consoles. Serial-port consoles not needed. `docs/research/consoles.md`
- [x] N consoles work as in ticket 09 and the unattended test covers all of them (`consoles16` suite: all 16 screens; the Alt keys by hand)
- [x] Limits recorded with their reasons (`docs/research/consoles.md`, `docs/sysgen.md`): the EGA has 8 text pages, the screens of consoles 7 and up take 4K of RAM each at the top of memory, and the operating system's 64K segment, which 16 consoles fill to within 6K
- [x] Default stays 2 consoles (the shipped setting; `docs/sysgen.md`)

- 2026-11-30: the console count is now a system setting (ticket 28); 8 consoles boot and the eighth runs commands in the `sysgen` suite. Memory and start-up time are still not measured.
