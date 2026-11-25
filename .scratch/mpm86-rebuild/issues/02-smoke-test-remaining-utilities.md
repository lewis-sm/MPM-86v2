# 02: Smoke-test the remaining 2.0 utilities, unattended

**What to build:** The test image runs the rebuilt 2.0 utilities that have only been built, not run: ED, ERA, REN, SET, TYPE, ABORT, ATTACH, CONSOLE, DSKRESET, ERAQ, SPOOL, SSPOOL, GENCMD and GENDEF. The commands are typed by the XIOS autotype feature, and the host judges success from the disk image afterwards (files erased, renamed, copied, attributes set, GENCMD/GENDEF output files created). Utilities that cannot be checked from the image are checked another way and the limitation is written down.

**Blocked by:** None (can start immediately)

**Status:** done

**Priority:** normal

- [x] The host test prints one PASS or FAIL line per utility and exits non-zero if any fail
- [x] A utility that crashes or hangs the machine is reported as failed within a time limit, not as a hung test run
- [x] Failures found are either fixed or recorded as known issues with the cause

## Comments
- Done 2026-11-25. Build the image with `python tools/build_pc1640.py --kernel 20 --test utils` and run `python tools/test86.py --suite utils` (about 3.5 minutes, 15 checks, all PASS). The XIOS types the commands (autotype); a small helper `tests/SCR.A86` clears the screen and dumps what a command printed to a file (`scr c`, `scr d NAME`), and the host reads those files and the changed directory/file contents back from the image. A hung command shows up as a missing end marker (`DONE.TXT`) and the checks after it as not reached, within the time limit.
- What each check looks at: TYPE/CONSOLE/ATTACH/ABORT/SPOOL/SSPOOL their screen output; ERA, ERAQ, REN, SET, PIP, GENDEF, ED the files and attributes on the disk (GENDEF's PC360.LIB is compared with the reference from the build); DSKRESET only that the suite carried on (it has no visible effect).
- Found and fixed along the way: typed-ahead test text made TYPE and PIP (which poll the console and quit on any key) misbehave. The XIOS now shows autotype text only to a reader that waits for input (`const_poll`), not to the plain status call. SPOOL also quits when a key is pending, so the autotype text has a pause token (01h = 3 s) that the suite puts after `spool`.
- Known limitation: the rebuilt MP/M GENCMD reads DRI's own H86 record format (types 81h-85h, written by DRI's VAX `h86` tool), while our pipeline produces plain Intel hex with Intel's OH86, which it does not handle (it prints a bogus `CHECK SUM ERROR`; with ASM86 hex it writes a short file). The test therefore only checks that GENCMD runs and reports a missing input file (`CANNOT OPEN SOURCE`). The build itself uses the CP/M-86 GENCMD from cpm86-crossdev, which accepts both. A converter from OH86 output to DRI H86 would be needed to test it properly; not done.
- A SPOOL run needs the spooler's console polling kept in mind: it listed to a list device that discards output, so the test does not check printed output (that is ticket 11).
