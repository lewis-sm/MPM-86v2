# ZIP on MP/M-86: Zork I (side project, 2026-12-21)

Infocom's ZIP interpreter (the CP/M-86 version, source dated 8/18/84 by Rick Lay) is built for MP/M-86 as `ZIP.CMD`. It takes the story file on the command line, so one program runs any version 3 game: `zip zork1.z3` plays Zork I (release 23, serial 820428). The ZIP source and the story file are the owner's and are not in the repository (`build/apps/rasm86` holds `zip.a86` and `zork1.dat`).

**Licence.** The owner points to Microsoft's announcement of 2025-11-20 ([Zork I, II and III go open source](https://opensource.microsoft.com/blog/2025/11/20/preserving-code-that-shaped-generations-zork-i-ii-and-iii-go-open-source/)): the **game source code** of the three games is released under the MIT licence (`historicalsource/zork1`, `zork2`, `zork3` on GitHub), with no rights to trademarks, packaging or other assets. The announcement does not release compiled story files (it shows building `zork1.zil` into a `.z3` with ZILF) or an interpreter, so the ZIP source and a ready-made `.z3` or `.dat` stay outside what we know to be free; they are not committed. (Read from the announcement; the repositories were not opened.)

## Build and run

```
python tools/build_zip.py [--game zork1.z3 ...] [--assembler asm86|rasm86] [--src zip.a86] [--out DIR]
python tools/test86.py --hd --build --suite zork         # ZIP ZORK1.Z3: starts, answers two commands, QUIT returns to the prompt
```

`build_zip.py` patches a copy of the source (the owner's file is not changed), assembles it with ASM86 and GENCMD, or RASM86 and LINK86, under emu2, and writes `ZIP.CMD` and the story files named with `--game` (any number; default `zork1.dat`) to `build/apps/zork`. Add that folder to a user area of the hard-disk manifest (`{"user": N, "name": "ZIP and Zork", "source": {"type": "folder", "path": "build/apps/zork"}}`), or `build.py --add build/apps/zork`, and run:

```
zip zork1.z3        the game file; with no extension .DAT is assumed
zip                 prints "Usage: ZIP gamefile"
```

A game that is missing gives `Fatal error: Game file not found`. The save file has the game's name and the extension `.SAV`, so each game keeps its own. Both assemblers' programs pass the `zork` suite. Other version 3 games (Zork II and III, once built from their source with ZILF) should run the same way; untried. Versions 4 and up of the Z-machine need a different interpreter.

## What stopped the compile and the run

| Where | Problem | Fix |
|---|---|---|
| RASM86 | `MOV AX,OFFSET PADCHR`: `PADCHR` is a number (`EQU 5`), and RASM86 refuses `OFFSET` of a number (error 8, illegal operands). ASM86 accepts it, and in our hands assembled the source with no errors. | `MOV AX,PADCHR` |
| the game file | the source opens the fixed names `SEASTALK.DAT` and `SEASTALK.SAV` | the name comes from the command line (the loader's default FCB at 5CH is copied into the game FCB, and its name into the save FCB); no name prints the usage |
| MP/M-86 | `INT 224` does not keep BP, SI or DI ([real-software.md](research/real-software.md)); ZIP keeps its Z-machine stack pointer in DI, so it stopped with `Fatal error: Illegal operation` after the first screen | every system call goes through `BDOSX`, which saves BP, SI, DI and ES |
| MP/M-86 | function 53 (get max memory) already allocates, and the source asks for FFFFH, so ZIP took every free partition and no other console could start a program (and then took a second 64K with function 55) | ask for 64K at the start, skip the second allocation |
| MP/M-86 | on its first read ZIP waits for a key to seed the random numbers by polling `INT 40` (the original machine's keyboard status). Nothing answers that interrupt here, so it looped forever | BDOS console status (function 11) |
| the screen | the source's terminal strings (init, reset, status line start and end) are ANSI/VT100: clear screen `ESC [ 2 J`, scroll region rows 2 to 24 `ESC [ 2 ; 24 r`, reverse video `ESC [ 7 m` and cursor addressing `ESC [ row ; col H`. They sit in a 256-byte block at the start of the data segment (an `INTERLOG.CNF` file replaces it). They are not ADM-3A or ADM-31 codes, and our H19 console ignores them, which left the status line in the wrong place and the prompt at its end | no new terminal type: our VT100 console already supports every sequence used, so the init string now starts with `ESC <` (become a VT100) and the reset string ends with `ESC [ ? 2 l` (back to H19) |

emu2 (CP/M-86) cannot check the last change: its console status never reports a piped key as ready. The `zork` suite on MP/M-86 does.

## Not done

- Screen note (it works): the status line with the room, score and moves on the top row, the story scrolling below it, the prompt on row 24; the suite checks the top row). The console ends as H19 after `quit`, whatever it was before; a console that was a VT100 needs `term vt100` again.
- The opening text sits in the middle of the screen: the game prints it from the bottom of the scroll region, as it did on the original terminal.
- Save and restore (`SAVE`, `RESTORE`) were not tried; the source's save routine was heavily rewritten (header comment) and writes `NAME.SAV`.
- Zork II and III, and other version 3 games.
- Real keyboard typing (the suite types through the XIOS).
