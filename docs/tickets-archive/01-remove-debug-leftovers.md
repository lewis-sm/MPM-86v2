# 01: Remove the debug leftovers

**What to build:** The boot screen and the loader behave like a finished system. The XIOS no longer contains the heartbeat display code, and the loader no longer prints raw status/track/record/drive hex on a read error; it prints a short readable error message instead.

**Blocked by:** None (can start immediately)

**Status:** done

**Priority:** normal

- [x] The floppy boots to the `0A>` prompt with nothing drawn outside normal console output
- [x] A forced read failure (for example a truncated image) shows a short error text, not hex
- [x] The unattended concurrency test still passes

## Comments
- Done 2026-11-25. XIOS: removed the heartbeat display code (tick interrupt and idle process), its variables and the `debug`/`heartbeat` switches (the INT 08h hook is no longer wrapped in `if not debug`), and replaced the hex `dskdiag` with `Disk read error on drive X:` / `Disk write error on drive X:`. Loader BIOS: the hex dump on a read error is replaced by `Loader: disk read error`.
- Checked on 86Box: clean boot shows only the sign-on and `0A>`; `dir b:` (no drive B) prints `Disk read error on drive B:` followed by the BDOS's own `Bdos Err On B: Bad Sector`; an image with a MPM.SYS block pointed beyond the disk prints `Loader: disk read error` then `Bdos Err On A: Bad Sector`; the unattended concurrency test passes (`PASS alen=08 bstart=01 bend=03`).
- A truncated image is not usable for forcing errors: 86Box derives the geometry from the file size and the boot sector's own `Boot error` appears first.
