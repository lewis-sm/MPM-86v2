# Real application programs on MP/M-86 (ticket 20)

What has been run on this build, what went wrong and why. None of these programs is part of the repository; each is the owner's own copy, kept under `build/apps` or `vendor/apps` (git-ignored), and their licence status has not been established. Never publish them.

## Results (2026-12-09)

| Program | State | Notes |
| --- | --- | --- |
| WordStar 3.30 | works | `docs/research/wordstar.md`. Edits and saves, on both consoles. |
| SuperCalc 2 | works as `SC2M.CMD` | Needs `term vt100`. Screen, arrows, save and load work (owner). Function keys do not. |
| Rogue | partly works, as `ROGUEM.CMD` | Needed a patch, below. Saving a game seems to work (owner); the screen is not always right during play. Parked until a more original copy is found. |
| Turbo Pascal 3.00B | works; as `TURBOM.CMD` it leaves memory for the other consoles | Needs `term vt100`. Edit, save, reload, compile and run (86Box). The original takes all memory while loaded: another console gets `Not Enough Memory`; `TURBOM.CMD` limits it (below, `turbo` suite). |
| MBASIC 5.22 (`MBAS522`) | works | `SAVE`, `NEW`, `LOAD`, `LIST`, `RUN` (86Box). |
| CIS COBOL Level II (Victor 9000 disk) | reported working by the owner | What was tried is not recorded. |
| CIS COBOL, earlier release (Victor 9000 disk 005) | does not work | `cobol` and `runs` stop with `Close Checksum Error`, BDOS function 16 (86Box): the same check as dBASE, ticket 26. Not kept. |
| dBASE II 2.41 | starts; database operations fail | BDOS file control block checksum, `docs/research/dbase.md`, ticket 26. |

Two different programs at once: `SC2M` on console 0 while WordStar on console 1 edited and saved a file (86Box, 2026-12-09). SuperCalc then held its own partition and one 128K block, and five 64K partitions were free.

## Two ways a CP/M-86 program can fail here

Both programs below were written for single-user CP/M-86. `python tools/patch_apps.py` makes the patched copies and leaves the originals alone.

## Digital Research C 1.32 (2026-12-11)
Tried because Aztec C failed with open-file errors. MP/M-86 2.0 is short of two things it expects:
- **Load drive.** The kernel puts the command's FCB drive code in base page byte 50h (0 = none typed, 1 = A:). DRC's start-up takes it as 0 = A: when the version call says MP/M (`ah` = 11h), so started from C: it looked for `DRC860` on A: ("Disk read error on drive A:"). Patch: the version test never matches.
- **Relocation.** Its programs are CMD files with fix-up records, and MP/M-86 2.0 applies none. Their start-up (`m.init.reloc`, quoted in the upgrade disk's `STARTUP.A86`) falls back on an auxiliary group in base page byte 2Dh. `DRC861` has that group; `DRC`, `DRC862`, `DRCRPP` and everything LINK86 1.4 builds with `CLEARS.L86` have one fix-up (the test itself) and no group, and stop with "You must link with LINK86 V1.2 or later". Patch: store the value in the three programs, and drop the test from `CLEARS.L86`.

Under 86Box, from the patched copy: `drc test`, `link86 test`, `test` runs with the right integer, long, float and double results; DRI's `R` loader (`r sample`) also runs a program linked with the unpatched library. The large model (`drc sample -b`, `link86 sample`, `sample`) runs with no help: its programs get the auxiliary group.

### MP/M-86 does not preserve BP across a system call

The entry point for `INT 224` switches to the process's own stack with `mov bp,es ! mov ss,bp` (`x/02/SUPIF.SUP`, `user_entry`) and returns without restoring BP. So after any BDOS call, BP no longer holds what the program put in it. SI and DI are not preserved either.

Rogue's run-time library saves and sets the user area in one routine that reads its argument through BP *after* a BDOS call. It therefore set a garbage user area, looked for `INIT.OVR` there, and reported `Error 10 loading overlay: init`. 10 is the game's own number for "cannot open the overlay file", not an MP/M error code. MP/M had returned a plain "file not found".

The patch (`ROGUEM.CMD`) pushes the argument before the call and pops it after.

**Signs that another program has hit it:** it works under CP/M-86 and here misbehaves right after file or console calls, in ways that do not follow from the call: wrong user area or drive, a corrupted variable, a crash. A kernel change would fix it for every program, but the kernel is unmodified so far (as for ticket 26).

### Function 53 allocates all of memory

SuperCalc asks for the largest block (function 53, asking FFFF) and then allocates it (function 56), again while the extension byte it gets back is 1. In MP/M-86 function 53 itself allocates (`x/02/CPMMEM.MEM`, `maxmem_entry`) and always returns 1, so SuperCalc takes every free partition, and another console gets "out of memory". No system setting limits it: the kernel stores `max_paragraphs_per_process` and never reads it.

The patch (`SC2M.CMD`) asks for 128K at most and three blocks at most.

### Turbo Pascal holds all of memory because its header asks for it (2026-12-22)

Unlike SuperCalc, Turbo Pascal makes no function 53 or 56 call to size itself (the only INT 224 calls in `TURBO.CMD` are the console and file ones). Its CMD header says it: the data group has a minimum of 0278h paragraphs and a **maximum of C000h** (768K), and the loader gives a program its maximum. The patch (`TURBOM.CMD`, `tools/patch_apps.py tp3`) changes that one word, at file offset 10h, to 2000h (128K). Under 86Box the `turbo` suite (`--hd`) runs `TURBOM` on console 0 and `dir` on console 1: Turbo Pascal's menu shows with 63617 bytes free for the text and the listing runs. With the original `TURBO.CMD` the same script stalls (the second console cannot even run its screen-dump command).

Not tried: compiling a large program in `TURBOM` (128K of data group might be too little for it; raise the word if so).

## Open

- SuperCalc 2 has no function-key support of its own. Installed for a **Zenith Z-19** (works without the VT100 mode, owner 2026-12-22) it names two keys, RED (help) and BLUE (keypad shift): in its install data they are `ESC Q` and `ESC P`, the H19's blue, red and gray keys, which the XIOS did not send. Since 2026-12-22 an H19 console sends `ESC P`, `Q`, `R` for F1 to F3 and `ESC S` to `W` for F4 to F8 (`docs/terminal.md`, checked by the `terminal` suite; the attended `realkeys` suite types them too and has not been rerun). Owner 2026-12-22: F1 (blue, keypad shift) and F2 (red, help) work in SC2.
- Rogue (parked, owner 2026-12-09): the screen during play. The owner's `Error 10` on saving a score was a missing file: the game loads three overlays, `INIT.OVR`, `SAVE.OVR` and `SCORE.OVR`, and the copy lacked the third. With it added, quitting returns to the prompt with no error; whether a score is kept was not checked. A copy to test should have all three.
- Turbo Pascal: `TURBOM.CMD` limits it to 128K (above); a large compile in it is not tried.
