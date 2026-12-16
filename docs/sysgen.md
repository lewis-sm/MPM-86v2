# System generation: changing the MP/M-86 settings

On a 1981 system you ran `GENSYS` on the machine to choose the number of consoles, the memory partitions and so on, and it wrote `MPM.SYS`. Here you do that on the PC that builds the disk image.

## Why it is done on the PC

**We do not have the MP/M-86 2.0 source code of GENSYS**, nor a 2.0 GENSYS program. The 2.0 source archive should hold it on disk 09, but files such as `GS.PLM`, `GL.PLM` and `GSALL.CPM` contain only 128-byte error messages from the computer they were copied from ("file not found"): they were never saved. So GENSYS cannot be rebuilt like the other utilities.

What we have is DRI's **2.1** GENSYS program, which accepts the modules we build from the 2.0 source. The build runs it on the PC, under the `emu2` emulator (`tools/gensys.py`), and types the answers from your settings file. The 2.1 program is not put on the disk images ([decision](adr/0001-drop-the-2.1-kernel-path.md)); the `GENSYS` command there only points here.

## Changing the settings

Close 86Box, then either answer the questions:

```
python tools/build_pc1640.py --hd --gensys
```

or edit `sysgen-hd.ini` in the project folder and build:

```
python tools/build_pc1640.py --hd
```

For the floppy, leave off `--hd`; its file is `sysgen-floppy.ini`. Each image has its own file (the Olivetti M24 has `sysgen-m24-floppy.ini` and `sysgen-m24-hd.ini`; [machines.md](machines.md)). Your files on the disk are kept.

- **The questions** are GENSYS's, in its order, followed by one of ours (the terminal). All numbers are hexadecimal. The value in parentheses is the current one; press Enter to keep it. A wrong answer is explained and asked again. Nothing is saved until the last question; Ctrl-C stops without saving or building.
- **The file** is created with the shipped values by the first build of your disk, and each setting has a comment. Delete it to go back to the shipped values. It is yours: git ignores it.
- **A mistake in the file** stops the build with a message before anything is changed. `--gensys` also reads the file first, so correct or delete a faulty file before using it.
- `--settings FILE` builds with another settings file, for example to keep several set-ups.

## The settings

| Question | Shipped (hex) | Allowed |
|---|---|---|
| Starting paragraph of the operating system | 1008 | fixed: the boot process loads the system there |
| System consoles | 2 | 1 to 16. The XIOS is built for the same number. Alt-F1 to Alt-F10 show consoles 0 to 9, Alt-1 to Alt-6 show 10 to 15. 2, 8 and 16 are tested. **With more than 8 consoles the top of memory is a screen store** (see below). |
| System printers | 1 | 1 or 2. Printer 0 is the parallel port; 2 adds COM1 as printer 1 ([printing](printing.md)). With 1, the system leaves COM1 alone. The XIOS is built for the same number. |
| Total character control blocks | 5 | at least consoles + printers (8 consoles need 9, 16 need 11 hex = 17) |
| Compatibility attributes | N | Y or N |
| Ticks per second | 32 (50) | fixed: the XIOS sets the timer to 50 a second. GENSYS's own default, 3C, would make the clock wrong. |
| System drive | boot | a drive of the system. The build puts the commands on the boot disk only (C: hard disk, A: floppy), so another drive gives a warning. |
| Temporary file drive | boot | a drive of the system |
| Locked records, per process / total | 10 / 20 | 0 to FF, per process not above the total |
| Open files, per process / total | 10 / 20 | 1 to FF, per process not above the total |
| Day file logging | Y | Y or N: show the time as each command loads |
| Flags | 20 | 3 to FF |
| Extra process descriptors | 20 | 0 to FF |
| Maximum paragraphs per process | FFFF | 1 to FFFF. **Has no effect**: the kernel stores it and only STAT displays it; with 3000 a process still gets a 6FC5-paragraph block (`--test maxmem`). Leave it at FFFF. |
| Queue control blocks | 20 | 1 to FF |
| Queue buffer area, bytes | 200 | 1 to FFFF |
| Extra memory descriptors | 30 | 0 to FF |
| Memory partitions | eight of 64K, 2000 to 9000 | start:length in paragraphs (16 bytes), upwards, not overlapping, ending at A000 (640K) or below |
| Resident processes | CLOCK, MPMSTAT, TMP | CLOCK and MPMSTAT may be left out; TMP gives each console its prompt |
| Terminal each console starts as | H19 | H19 (includes VT52) or VT100 (ANSI): see [terminals](terminal.md). This one is our XIOS's, not a GENSYS question: it is asked after the resident processes, and the file keeps it under `[xios]`. |
| Keep row 25 for the status line | Y | Y gives every console 24 rows for programs and keeps the bottom row free (ticket 35). The row then shows `MP/M-86  Console n  User u  Printer p  Drive X:` for the console's command line (its TMP process): the STATUS resident process (`xios/STATUS.A86`) refreshes the text twice a second and the XIOS paints it. Y adds STATUS to the system (it is not in the resident-process list because it follows the setting). Before the first refresh the row shows `MP/M-86  Console n`. Cursor movement, scrolling, clearing and scroll regions stop at row 24. Also ours, under `[xios]` as `statusline`; asked last. |
| Status line attribute | 70 | The video attribute of the status line, two hexadecimal digits (01 to FF): 70 is reverse video (black on white), 07 normal, 1F white on blue, 4F white on red. The attribute byte is the background in the high digit and the foreground in the low digit (MDA: only 07, 0F, 70, 78 and the underline 01 look different). Used only when the status line is kept. Also ours, under `[xios]` as `statusattr`; asked after the row 25 question, only when that is Y. |

The allowed ranges are what our checks accept. They do not prove that every combination works: values below the shipped ones for flags, process descriptors, queues and memory descriptors give a warning because nobody has tried them.

**Memory partitions.** A program loads into one free partition, so the partitions set how many programs run at once and how large each can be. 1000 paragraphs are 64K. If the first partition starts inside the operating system, GENSYS shortens it and the build says so.

## More than 8 consoles

The PC1640's video memory holds 8 text pages, so up to 8 consoles each have a page of their own. With more, consoles 0 to 6 keep their pages and consoles 7 and up share page 7: the one that is shown is on the page, the others keep their screens in RAM and swap in when you switch to them (an estimated 5 ms). The RAM, 4K a console from 7 up (`(consoles - 7) * 100` paragraphs), is the **top of the 640K**: 9 consoles start it at 9F00, 16 at 9700. MP/M hands programs only the memory in the partitions you give it and knows nothing of this RAM, so every partition must end below it: a program loaded over a hidden screen would overwrite it, and the screen being written would corrupt the program. The build refuses a setting where one does not, and says where to end it. The settings file carries the same note. The default partitions run to A000, so with more than 8 consoles shorten or leave out the last ones, for example for 16 consoles `2000:1000, 3000:1000, ..., 8000:1000, 9000:700`. [How it works](research/consoles.md).

Each console also costs the operating system about 850 bytes (its terminal record, a process and its stack): with 16 the system ends at paragraph 1E5D, with 2 at 1B7E. The system must stay within 64K (it cannot pass 2008), so 16 consoles leave 6K, room for about seven more. 16 is the most the User's Guide recommends and the most we allow; more were not tried.

## After a build

`build/pchd/gensys.log` (floppy: `build/pc1640/`) is GENSYS's own report, including where the operating system ends. On the machine, `mpmstat` shows the consoles and memory partitions in use.

## Test images

`--test` builds always use the shipped values, so your settings cannot break the tests. The `sysgen` suite builds with `tests/sysgen-test.ini` (8 consoles, four 128K partitions, no day file, no CLOCK) and checks them in 86Box: `python tools/test86.py --build --suite sysgen`. The `consoles16` suite uses `tests/consoles16-test.ini` (16 consoles, partitions to 9700): `python tools/test86.py --build --suite consoles16`.
