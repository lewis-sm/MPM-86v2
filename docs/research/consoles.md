# Multiple consoles on the PC1640 (ticket 09, 2026-11-25)

The number of consoles comes from the system settings (`docs/sysgen.md`, shipped value 2): the build gives it to both GENSYS and the XIOS (`nconsoles` in the generated `sysgen.lib`). Each console has its own TMP, so each shows the MP/M banner and a prompt.

## How it works
- **Output:** the XIOS no longer calls INT 10h for the console. `conout` writes straight into the console's own text page (segment `0B800h + 100h * n`, 80x25, attribute 07) and keeps a cursor cell per console (`cur`). It handles CR, LF, BS, TAB and FF (clear the page); BEL is ignored; the page scrolls at the bottom. A hidden console therefore keeps its screen and never blocks on output. (The terminal codes it understands are now in `xios/CONOUT.A86`, `docs/terminal.md`.)
- **Display:** `hwcursor` points the 6845/EGA CRT controller (ports 3D4/3D5, registers 0Ch/0Dh start address, 0Eh/0Fh cursor) at the page of the console in `active`.
- **Switch keys:** Alt-F1 .. Alt-F10 show console 0 .. 9, Alt-1 .. Alt-6 show 10 .. 15 (ticket 10, below). The XIOS hooks the keyboard interrupt (INT 09h, `kbdint`): after the BIOS handler has stored the key, a key with BIOS code AL=0, AH=68h..6Fh is taken out of the buffer again and the console is switched. (A first version looked at the buffer from the 50 Hz tick; the waiting reader always took the key first.)
- **Input:** only the visible console reads the keyboard; `const` and `conin` return nothing for a hidden console. Poll devices are 2n (input of console n) and 2n+1 (output); the list device follows at 2*nconsoles. `polldev` works for any `nconsoles`.
- **User number:** the TMP of console n starts in user area n (prompt `1A>` on console 1), so files saved in user 0 are not found there until `user 0` is typed. This is standard MP/M behaviour, not an XIOS choice.
- **Test builds:** autotype text can address a console: byte 02h followed by a digit makes the text that follows go to that console, 03h plus a digit switches the screen. `tests/SCR.A86` got `scr d NAME [n]` (dump the page of console n, default the caller's, with a first line `TICK xxxx` from the BIOS timer) and `scr s` (hold the console 15 s, then write `SLEEP.TXT`).
- **Tests:** `python tools/build_pc1640.py --test consoles`, then `python tools/test86.py --suite consoles` (about 2 min): console 1 types a file while console 0 is held by `scr s`, timer words prove the overlap, and each page keeps only its own text. `--test switch` builds an image that only shows console 1 for about 20 s (look at the window). Alt-F2 / Alt-F1 were also checked by hand with `tools/emukey.ps1 "~2"` (`~n` = Alt-Fn) and screenshots.

## 16 consoles (ticket 10, 2026-12-09)

MP/M-86's User's Guide says it "can reasonably support from four to sixteen system consoles". The system is built and tested with 16 (`tests/consoles16-test.ini`, the `consoles16` suite). The number is the one system setting (`docs/sysgen.md`); everything below follows from it.

**Video pages.** The PC1640's EGA has 8 text pages in the window at B8000h (4K each), so 8 consoles can each have a page and 9 to 16 cannot. With more than 8 consoles (`nconsoles gt 8` in `xios/XIOS.A86`):
- consoles 0 to 6 keep their pages; consoles 7 and up share page 7;
- the one of them that is shown has its screen on page 7, the others keep theirs in RAM, 4K each, at the top of the 640K (`bufseg` in the generated `sysgen.lib`; `tools/sysgen.py` `screen_store`);
- `pgseg`, a table of one word for each console, says where its screen is now. `conout` and `clrpage` write to the segment the table gives, so no output routine knows about the swap.

**The swap.** A switch key only records the request (`swpend`). The 50 Hz tick does it (`doswitch`): it copies the page into the leaving console's buffer, the arriving console's buffer onto the page, and updates `pgseg`, `active` and the cursor (an estimate of about 5 ms, not measured). `conout` holds the tick's dispatching off (`nodisp`) while it runs, and the tick leaves a request until that is clear, so a screen is never swapped while a console is part way through writing to it. A request made while another is waiting replaces it (a switch a tick after another is lost).

**Switch keys.** Alt-F1..Alt-F10 are consoles 0 to 9; the PC's BIOS has nothing for Alt-F11 and Alt-F12, so Alt-1..Alt-6 are consoles 10 to 15. Both are taken from the BIOS keyboard buffer in `kbdint` as before.

**For the tests.** The XIOS leaves the shown console at 0040:00F0 and the screen store's segment (0 if none) at 0040:00F2, in the BIOS "intra-application communication area", so that `tests/SCR.A86` can find a console's screen (`scr d NAME n`, n in hexadecimal). Autotype console numbers are hexadecimal digits (`` and `` followed by `0`..`f`).

**Results (86Box, 2026-12-09).**
- GENSYS accepts 16 consoles (and 17 character control blocks); all 16 boot, each with its own TMP and prompt (`0A>` to `15A>`).
- `consoles16`: every console runs `CONSOLE` while hidden, consoles 7 to 15 are each shown in turn, and every screen then holds its own text and only its own. Console 9 and 15 were also read while shown (the page 7 route).
- By hand with a real keyboard: Alt-F10 shows console 9, Alt-6 console 15; typing `console` on console 15, switching to 10 to type there and back to 15 leaves both screens right.
- Not tried: more than 16 consoles; many consoles busy with output at once (the swap and `nodisp` are covered by reasoning and by the tests above, not by a stress test); Alt-1..Alt-6 and a loaded system on a real PC.

**Limits and costs.**
- *Video:* 8 pages is the hardware limit of the EGA text mode (and 4 on CGA); beyond it the screens are software. That is why 9 or more consoles take RAM.
- *RAM:* `(n - 7) * 4K` at the top of memory (9 consoles 9F00 to A000, 16 consoles 9700 to A000: 36K). Memory partitions must end below it, so with 16 consoles the usual eight 64K partitions become seven and one of 28K.
- *The system itself:* the operating system and the XIOS share one 64K segment from paragraph 1008. Each console costs about 850 bytes of it (record, process and stack): 2 consoles end the system at 1B7E, 16 at 1E5D. The segment ends at 2008, so 16 consoles leave 6K. This is the real ceiling on the console count for this XIOS (about 7 more).
- *Switching:* a key press takes up to 20 ms to show, and a swap (estimated 5 ms) stops everything else.
- *Start-up:* 16 consoles were at their prompts within 110 s of starting 86Box (2 take about a minute); not timed more closely.

