# 12: Investigate why a second P_CLI call fails (optional)

**What to build:** An explanation (and a fix if one is cheap) of why a program's second P_CLI call returns error 0x20 after the first call succeeded: console ownership, the CLI queue, or something in our XIOS. Today a program cannot start two other programs itself; knowing why decides whether that is expected MP/M behaviour or our bug.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Priority:** low (optional)

- [ ] The error's meaning is established from the source or a small experiment
- [ ] Recorded as expected behaviour, or fixed with a test that starts two programs from one
