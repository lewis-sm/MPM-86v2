# 02: Smoke-test the remaining 2.0 utilities, unattended

**What to build:** The test image runs the rebuilt 2.0 utilities that have only been built, not run: ED, ERA, REN, SET, TYPE, ABORT, ATTACH, CONSOLE, DSKRESET, ERAQ, SPOOL, SSPOOL, GENCMD and GENDEF. The commands are typed by the XIOS autotype feature, and the host judges success from the disk image afterwards (files erased, renamed, copied, attributes set, GENCMD/GENDEF output files created). Utilities that cannot be checked from the image are checked another way and the limitation is written down.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Priority:** normal

- [ ] The host test prints one PASS or FAIL line per utility and exits non-zero if any fail
- [ ] A utility that crashes or hangs the machine is reported as failed within a time limit, not as a hung test run
- [ ] Failures found are either fixed or recorded as known issues with the cause
