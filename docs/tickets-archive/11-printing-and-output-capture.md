# 11: Printing and output capture

**What to build:** Output sent to the system's printer device (and the spooler) reaches somewhere the host can see it: a printer attached to the emulated PC1640's parallel port and captured to a host file, so a test can check what was printed. The XIOS list device is no longer a stub that discards output.

**Blocked by:** None (can start immediately)

**Status:** done (2026-11-30)

**Priority:** low (later stage)

- [x] `type` or `pip` to the printer device produces the text in a host-side capture file
- [x] The spooler (SPOOL/SSPOOL) path is exercised or its limitation written down
- [x] An unattended test checks the captured output

## Comments
- 2026-11-29: owner asked to start with the serial port. Printer 0 is COM1 (9600 8N1, CTS handshake, polled), captured by 86Box's "File (COM)" device. Suites `serial` (both consoles, contention, Ctrl-P, spooler) and `noprinter` (job waits, ABORT frees it). Use and limits: `docs/printing.md`.
- 2026-11-30: owner confirmed serial printing in their own 86Box hard-disk setup.
- Open: the parallel port (decide which printer number it gets). Not measured: printing speed while another process is busy (polled output).
- 2026-11-30: parallel port added as printer 1 (378h, polled status, strobed by the XIOS); printer count is a system setting (1 or 2, shipped 2). New suite `parallel`; `noprinter` covers both ports. Not tried on real hardware; speed under load not measured.
- 2026-11-30: owner wants COM1 free for communication programs. Replaces the entry above: the parallel port is printer 0 and the only printer shipped; `printers = 2` adds COM1 as printer 1 and only then does the XIOS set COM1 up. Suites: `parallel` (shipped system), `serial` and `noprinter` (two printers).
