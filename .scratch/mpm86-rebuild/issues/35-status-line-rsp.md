# 35: Status line RSP (console, user and printer shown on row 25)

**What to build:** A status line on the bottom row of every console, like the CP/M status-line utilities: it shows the console number, the current user number and the list (printer) device of the process at that console's command line. It is made of two parts:

1. **A status RSP** (assembly, built like the CLOCK RSP and added to the system at SYSGEN). Every second or so it walks the system's process list, works out for each console which process is in the foreground and what its user number and list device are, and writes the result as ready-to-display text into a status buffer in the system data area.
2. **An XIOS hook** that paints the buffer. The XIOS owns the console text pages (`xios/CONOUT.A86`, segment `0B800h + 100h * n`), so it copies the text for console *n* into row 25 of that page. It is the one place that knows which page is visible and can never collide with a program's own output. The RSP never touches video memory or the console.

**Why this split:** an RSP that wrote through the console would fight with foreground programs (scrolling, clears) and would have to attach each console. Painting from the XIOS avoids that, and the RSP stays a plain data collector.

**Design points to settle first:**
- **Reserve row 25.** `conout` today uses all 25 rows (scroll at the bottom, FF clears the page). Limit the scroll region and the clear to rows 1-24 and keep the cursor out of row 25. Check `docs/terminal.md` for any code that addresses row 25 and update it. A program that reads the screen size will still see 25 rows, which is the cost of the simple route; note it in `docs/divergences.md`.
- **Where the buffer lives.** A fixed area in the XIOS data (SYSDAT segment, since the first XIOS is the 8080 model) with one 80-character line per console. The RSP gets its address from the XIOS (a known offset or a XIOS-supplied pointer through a system call) rather than from a hard-coded number.
- **Where the XIOS paints.** Either in the 50 Hz tick ISR (every Nth tick) or when the console is switched (Alt-F1/F2) plus once per RSP update. Painting must keep the ISR short and avoid the BIOS gate. Writing 80 cells to a text page from the tick is cheap. Decide by measuring; the `timing` suite (ticket 21) checks the tick against the wall clock.
- **What the RSP reads.** The process descriptor fields (console, user number via PD, list device) and the list of PDs from the system data segment (System Guide structures; read them before coding, since a wrong offset fails silently). Decide how "the process at the command line" is chosen when several run on a console (for example the one that owns the console in the console-owner field).
- **Format.** For example `Console 1  User 0  List 0  Drive A:` in reverse video. The attribute and the fields can come from a `sysgen` setting (`docs/sysgen.md`). Printer shown as `LST: n` or `none`.
- **Switching off.** A SYSGEN setting (or leaving the RSP out) must give the old 25-line behaviour.

**Not in scope:** the kernel stays unmodified (ticket 26 deferred); no change to `vendor/dri-src`. The RSP is our own source in `rsp/` or beside the CLOCK build, whichever the repo already uses.

- [x] Read the System Guide process-descriptor and system-data layouts and CLOCK RSP source; offsets noted in `docs/research/status-line-rsp.md` (to be confirmed against the System Guide PD table)
- [x] Reserve row 25 in `conout` (scroll, clear, cursor limits): the `statusline` setting (default N) and the `statusrow` suite (`tests/statusrow-test.ini`)
- [x] Status buffer and XIOS paint code: `statbuf` (80 characters a console) is painted into row 25 of every console every second by the tick (`paint` in `xios/XIOS.A86`); its offset is at 40h:0F4h for the RSP; until the RSP writes it the text is `MP/M-86  Console n` (`statusrow` suite). Not measured yet: the cost of the paint in the tick
- [x] Status RSP: `xios/STATUS.A86` loops on a 25-tick delay, finds each console's `Tmp` PD on the thread list and writes console, user, list device and drive into `statbuf`; GENSYS gets it only with `statusline = Y` (`sysgen.answers`, `build_pc1640.py`). Lessons: a `byte ptr`/`word ptr` equate used as an operand assembles as an immediate (read through BX instead); a flag can have one waiter, so it delays rather than waiting on the CLOCK's flag. Test: `statusrow` (console 0 and 1 lines, `USER 5` shows). The list device is stored as printer number + number of XIOS consoles (`COMMAND.SUP` subtracts `ncondev`), so the RSP subtracts it: the line shows `Printer 0` (PD offsets 13h user, 20h console, 24h list device confirmed against `x/02/PD.DEF`)
- [ ] SYSGEN setting to include the RSP and to choose the attribute (`tools/sysgen.py`, `docs/sysgen.md`)
- [ ] 86Box test: `test86.py` suite that reads text page row 25 for each console and checks the console number, user number (after `USER n`) and list device; existing suites still pass (default build unchanged or deliberately updated)
- [ ] Both machines (PC1640 and M24) tried; HD and floppy images
- [ ] `docs/divergences.md`, `docs/sysgen.md`, `docs/terminal.md`, `docs/machines.md` (if per machine), README features updated

**Priority:** low

**Blocked by:** nothing

## Comments
- 2026-12-15: Ticket written after the side-question about Turbo Pascal 3. Turbo Pascal was judged awkward (ES:BX return values, no detach, drawing collides with programs); an assembly RSP plus an XIOS paint hook is the chosen design.
