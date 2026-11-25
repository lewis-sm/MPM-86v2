# Multiple consoles on the PC1640 (ticket 09, 2026-11-25)

`nconsoles equ 2` in `xios/XIOS.A86`; the floppy is built with GENSYS `--consoles 2`. Each console has its own TMP, so each shows the MP/M banner and a prompt.

## How it works
- **Output:** the XIOS no longer calls INT 10h for the console. `conout` writes straight into the console's own text page (segment `0B800h + 100h * n`, 80x25, attribute 07) and keeps a cursor cell per console (`cur`). It handles CR, LF, BS, TAB and FF (clear the page); BEL is ignored; the page scrolls at the bottom. A hidden console therefore keeps its screen and never blocks on output.
- **Display:** `hwcursor` points the 6845/EGA CRT controller (ports 3D4/3D5, registers 0Ch/0Dh start address, 0Eh/0Fh cursor) at the page of the console in `active`.
- **Switch keys:** Alt-F1 .. Alt-F8 show console 1 .. 8. The XIOS hooks the keyboard interrupt (INT 09h, `kbdint`): after the BIOS handler has stored the key, a key with BIOS code AL=0, AH=68h..6Fh is taken out of the buffer again and the console is switched. (A first version looked at the buffer from the 50 Hz tick; the waiting reader always took the key first.)
- **Input:** only the visible console reads the keyboard; `const` and `conin` return nothing for a hidden console. Poll devices are 2n (input of console n) and 2n+1 (output); the list device follows at 2*nconsoles. `polldev` works for any `nconsoles`.
- **User number:** the TMP of console n starts in user area n (prompt `1A>` on console 1), so files saved in user 0 are not found there until `user 0` is typed. This is standard MP/M behaviour, not an XIOS choice.
- **Test builds:** autotype text can address a console: byte 02h followed by a digit makes the text that follows go to that console, 03h plus a digit switches the screen. `tests/SCR.A86` got `scr d NAME [n]` (dump the page of console n, default the caller's, with a first line `TICK xxxx` from the BIOS timer) and `scr s` (hold the console 15 s, then write `SLEEP.TXT`).
- **Tests:** `python tools/build_pc1640.py --test consoles`, then `python tools/test86.py --suite consoles` (about 2 min): console 1 types a file while console 0 is held by `scr s`, timer words prove the overlap, and each page keeps only its own text. `--test switch` builds an image that only shows console 1 for about 20 s (look at the window). Alt-F2 / Alt-F1 were also checked by hand with `tools/emukey.ps1 "~2"` (`~n` = Alt-Fn) and screenshots.

## A third and further consoles
To add one: raise `nconsoles` (and the `cur` table needs one more `dw 0`), and change the `--consoles` value in `tools/build_pc1640.py` to match. Nothing else is per-console in the code. What to watch:
- Video pages: EGA text mode 3 has 8 pages of 4 KB, a plain CGA 4 (16 KB). The PC1640 has EGA, so up to 8 consoles fit; more would need a software screen copy.
- Switch keys stop at Alt-F8 (8 consoles).
- GENSYS grows SYSDAT per console (not measured separately) and each console runs a TMP; TPA is still the 8 partitions of 64 KB, so many consoles compete for them.
- A hot key is only recognised from the keyboard interrupt; the BIOS keyboard handler runs on the current stack (small UDA stacks): same risk as before, now with a few more stack words.
- Not tried: three or more consoles on 86Box. Confidence is good for 3 or 4 (the code has no per-console special case); the open question is only memory and TMP start-up time. Ticket 10 should test with 4 and measure.
