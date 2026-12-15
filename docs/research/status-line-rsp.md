# Status line RSP: what the system gives us (ticket 35, 2026-12-15)

Reading notes before any code. Sources: `vendor/dri-src/x/05/CLOCK.A86`, `x/05/TMP.A86`, `x/01/SYSDAT.FMT`, `x/02/ABORT.RTM`, our `xios/XIOS.A86` and `xios/CONOUT.A86`.

## RSP skeleton (from CLOCK.A86)
- An RSP is one file: code segment at offset 0, then a data segment with a 16-byte header (the `sysdat` word GENSYS fills in), the PD at `010h`, the UDA at `040h`, the DMA buffer and stack at `140h`, and the initial stack frame (IP, CS, flags) at the end.
- The PD in the file: link, thread, status (`ps_run`), priority (CLOCK uses 190), flags (`pf_keep`, no kill), 8-character name, UDA segment, then disk/user/list-disk/list-user bytes, memory partitions, and so on.
- Code runs with `mov ds,sysdat` to address the system data area directly and calls the kernel with `int 224` (function in CX, parameter in DX). Calls we need: flag wait (132) on flag 2, the seconds flag the XIOS sets from the tick (`sec_flag`), or Delay (141).
- Build: `module("clock", "rsp")` in `tools/build_stock.py`; GENSYS takes the RSP by name (`RSPS` list in `tools/sysgen.py`, asked in that order). A new RSP of ours means a new entry there, a build step that assembles it, and the copy in `tools/build_pc1640.py` (line 551 ff.).

## Process descriptor offsets (PD-relative)
From CLOCK's layout and our `XIOS.A86` equates (`p_flag` 06h, `p_name` 08h, `p_cns` 20h):

| offset | field |
|---|---|
| 02h | thread (next PD on the thread list) |
| 06h | flags |
| 08h | name, 8 characters |
| 13h | user number |
| 20h | console |
| 24h | list device |

The user (13h) and list (24h) offsets come from the order of CLOCK's PD (`dsk,usr,ldsk,luser` after the UDA segment word at 10h, then org, net, parent at 1Ch..1Eh, then `cns,abort,cin,cout`, `lst`). Check them against the System Guide PD table before relying on them.

## Finding the right process per console
- The thread list starts at `thrdrt` in the system data area; each PD's word at +2 links to the next; the list ends with 0. `ABORT.RTM` walks it as `mov bx,offset thrdrt - p_thread` and then loads `p_thread[bx]`.
- `thrdrt` is at offset 072h in the stock layout: `tod` is at 07Eh (CLOCK hard-codes it) and six words (`thrdrt`, `qlr`, `mal`, `version`, `vernum`, `mpmvernum`) lie from `thrdrt` to `tod`, so `thrdrt = 07Eh - 0Ch = 072h`. Confirm with the assembler listing of `build/*/work/sysdat.lib` (XIOS has it as a symbol) before using it.
- **Which process shows at the command line:** each console's TMP (terminal message process) has the name `Tmp     ` (`TMP.A86` line 438) and the console number in `cns`. Its user number and list device are the ones the command line has, changed by `USER` and by attach. So: for console *n*, find the PD named `Tmp` with `cns = n` and read user and list. No ownership search is needed.
- Disk: not in the first version unless the PD's `dsk` byte (first byte after the UDA word) proves right; then show `A:`-style default drive.

## XIOS side
- The tick handler (`tickint`, `xios/XIOS.A86` ~188) already runs every 1/50 s with `nodisp` guarding console output; flag 2 is set once a second (`tick_count`, `sec_flag`).
- Each console has its own text page (`0B800h + 100h * n`, 80x25), up to eight; with more than 8 consoles, consoles 7 and up share one page and keep their screens in a RAM store (`dw_save`/`dw_load`). Status text must be written to wherever the console's screen currently is (`pgseg[bx]`).
- `CONOUT.A86` already has a scroll region per console (`t_top`, `t_bot`, default 0..24). Reserving row 25 means defaulting `t_bot` to 23, clamping the clear/scroll/cursor code that assumes 25 rows (`cmp ax,2000`, `mov ax,1920`, `mov cx,2000`, the `25` limits in `linecount` and cursor addressing), and keeping `ESC Y`/CUP and device reports within 24 rows. Our terminals treat the screen as 25 rows, so every such site needs a look.
- Painting must be done by the XIOS, not the RSP: the RSP fills `statbuf` (one 80-byte line per console, in the XIOS part of the system data area; the XIOS code segment cannot be written from the RSP), and the XIOS copies each line into row 25 of that console's page. A good trigger is the existing once-a-second point in the tick (or the console-switch point).

## Open questions
1. Does the RSP get the address of `statbuf` from a fixed offset (as CLOCK does for `tod`) or through the XIOS entry? A fixed offset keeps the RSP simple; the XIOS prints the offset at build time into a `.lib` for the RSP build.
2. Is the status line shown on hidden consoles' pages as well? Yes, paint every console's page; it costs 80 words each per second.
3. Reverse video attribute for the line (`70h`) is the default; make it a SYSGEN setting later.
4. Row 25 reservation is the large risk (the terminal code assumes 25 rows in many places). Do that first, as its own step, with the existing `consoles` suite as the regression test.
