# 01: Remove the debug leftovers

**What to build:** The boot screen and the loader behave like a finished system. The XIOS no longer contains the heartbeat display code, and the loader no longer prints raw status/track/record/drive hex on a read error; it prints a short readable error message instead.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Priority:** normal

- [ ] The floppy boots to the `0A>` prompt with nothing drawn outside normal console output
- [ ] A forced read failure (for example a truncated image) shows a short error text, not hex
- [ ] The unattended concurrency test still passes
