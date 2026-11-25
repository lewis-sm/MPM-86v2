# 11: Printing and output capture

**What to build:** Output sent to the system's printer device (and the spooler) reaches somewhere the host can see it: a printer attached to the emulated PC1640's parallel port and captured to a host file, so a test can check what was printed. The XIOS list device is no longer a stub that discards output.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Priority:** low (later stage)

- [ ] `type` or `pip` to the printer device produces the text in a host-side capture file
- [ ] The spooler (SPOOL/SSPOOL) path is exercised or its limitation written down
- [ ] An unattended test checks the captured output
