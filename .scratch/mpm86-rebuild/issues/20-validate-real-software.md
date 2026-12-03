# 20: Run real applications on MP/M-86 (validation, later)

**What to build:** Test period software running on the system, in the terminals (the consoles), to find compatibility problems with our XIOS and kernel. Candidates: dBASE II, WordStar and SuperCalc, in their CP/M-86 / MP/M-86 versions. For each: find a legitimate copy (user-supplied or abandonware with a clear status; do not publish these, same rule as the Intel tools), get it running, exercise basic use (WordStar: edit and save a file; SuperCalc: enter formulas, save, reload; dBASE: create a database, add, list, index), and run two at once on the two consoles. Record every failure with a cause (missing BIOS/XIOS call, console control sequences, timing, memory). Console control codes are likely the first issue, since our `conout` handles only CR LF BS TAB FF today and these programs expect a terminal type (ADM-3A / VT52 / IBM PC ANSI), so check each program's installer and decide the terminal type to emulate.

**Blocked by:** needs the user to supply the software (08 done; two consoles are enough to start, 10 not required)

**Status:** needs-info (WordStar works; the other programs need the user to supply them)

**Priority:** low

- [ ] Each program located and its licence status recorded (never added to the repo or `vendor.json` unless redistributable)
- [x] Terminal control sequences supported in the XIOS (or an installer setting chosen) for the programs' needs
- [ ] Each program starts, does its basic task, and saves/reloads data on the hard disk
- [ ] Two different programs running on the two consoles at the same time
- [ ] Findings note in `docs/research/` with the issues and fixes

## Comments

2026-11-26: started with WordStar (owner request). No copy in the repo or `vendor/`. Candidate: WinWorld "WordStar 3.30 for CPM-86" (browser download, https://winworldpc.com/product/wordstar/330); MS-DOS versions will not run. Waiting for the files in `vendor/apps/wordstar/`. Still to do once they arrive: check which terminals the installer (WINSTALL) offers and whether the copy is already set up for one, then add those control sequences to `conout` and a way to copy the files onto the hard-disk image.

2026-11-26: WordStar 3.30 (CP/M-86) installed for the Heath H19 with `tools/install_wordstar.py`; the XIOS handles the codes (`terminal` suite). The `wordstar` suite passes: new file, typed text, ^KD save, file checked from the host. Details and what was not tried: `docs/research/wordstar.md`.

2026-11-26: arrow keys mapped to the WordStar cursor keys for direct readers (`docs/research/wordstar.md`).

2026-11-26: Home, End, Page Up, Page Down, Insert and Del mapped as well.

2026-11-27: two copies of WordStar at once failed with "File Currently Open" on WSMSGS.OVR (owner). Fixed by giving the program files the read-only and system attributes (`.shared`); `wsshare` suite passes. The "two different programs" box still needs a second program.

2026-11-27: "Disk reset denied" when a second WordStar opened a document (owner): the hard disk was classed as removable. `PCHD.DEF` marks it permanent; `wsshare` checks it.

2026-11-27: dBASE II/86 2.41 installs and starts; database operations fail on the BDOS file control block checksum (works with it disabled in an experiment). Owner's decision: no change for now; recorded as ticket 26 (`docs/research/dbase.md`).
- 2026-12-02: owner ran SC2 (a spreadsheet, user-supplied) in user area 3 with `term vt100`: the screen displays correctly.
- 2026-12-03: owner: arrow keys and saving and loading a file work. Function keys only put a character on the screen (open: which key, which character, what SC2 expects; the XIOS sends `ESC O P`-`S` for F1-F4 and nothing for F5 up).
- 2026-12-03: **memory.** With SC2 loaded on console 2, console 1 got "out of memory" from `dir`; `mpmstat` (resident) still ran. Reproduced in 86Box: SC2 holds all eight partitions.
  - Cause: SC2 uses the CP/M-86 sequence: function 53 (maximum memory, asking FFFF), then 56 (allocate at that address), again while the returned extension byte is 1. In MP/M-86 function 53 itself allocates (`02/CPMMEM.MEM`, `maxmem_entry`) and always returns 1, so the loop runs until memory is gone. SC2 ignores the result of 56. Other CP/M-86 programs that use this sequence would probably do the same.
  - No system setting helps: the kernel stores `max_paragraphs_per_process` and never reads it, and a gap between partitions changed nothing.
  - `mpmstat` lists only one block for each process, so it does not show all that SC2 holds.
  - Workaround: a patched copy, `SC2M.CMD`, in user area 3 of the owner's hard-disk image (not in the repo). Changes to `SC2.CMD`, offsets after the 128-byte header: 7D0Eh `B8 FF FF` -> `B8 00 20` (ask for 128K at most); 7D6Bh `83 FB 10` -> `83 FB 06` (three blocks, not eight); 06ECh `08` -> `03` (the starting block count). In 86Box SC2 then holds its own partition and one 128K block (about 158K for data), four of the eight partitions stay free and `dir` runs on the other console. Not yet tried by the owner: the patched copy in use.
