# WordStar 3.30 on MP/M-86 (ticket 20), 2026-11-26

WordStar 3.30 for CP/M-86 runs on our system under 86Box: it opens a new file, shows its menus and status line, takes text, and saves the file to the hard disk.

## The copy used
User-supplied, in `vendor/apps/wordstar/` (git-ignored): WinWorld "WordStar 3.30 for CPM-86 (files)", 7z, SHA-256 `f90021c1f65ddac429fc34793e1b99afac852430ac81f185fa096fc5ea035842`. WordStar is MicroPro's proprietary software; its own notice forbids copying without authorisation, and we know of no licence for the download. Using it is the user's decision. Neither it nor images that contain it are committed or published.

It is the generic, uninstalled release (`WSU.CMD`, serial `WS9999XX`) with MicroPro's installer `WINSTALL.CMD` 2.01 and its data file `WS.INS`.

## Use it
1. `python tools/install_wordstar.py` runs `WINSTALL.CMD` under emu2 and writes `build/apps/wordstar/` (`WS.CMD` and the overlays).
2. `python tools/build_pc1640.py --hd --add build/apps/wordstar` puts them on the hard-disk image.
3. Boot it (`docs/NEXT.md`) and type `ws myfile.txt`. Files are in user area 0; console 1 starts in user area 1, so type `user 0` there first.
4. Test: `python tools/test86.py --hd --suite wordstar --build`.

## Terminal
The installer's menu has, among others, ADM-3A, DEC VT-100, Hazeltine and Heath/Zenith H89/19. We chose the H19: a small superset of VT52, so one decoder serves both. The installed `WS.CMD` holds a 24 x 80 screen and these sequences, and no start-up or exit strings:

| Sequence | Use |
|---|---|
| ESC Y row col (each + 32) | cursor position |
| ESC K | erase to end of line |
| ESC L / ESC M | insert / delete line |
| ESC p / ESC q | highlight on / off |

`conout` in `xios/XIOS.A86` handles these and a few more VT52/H19 codes (listed in its comment); the `terminal` suite checks the screen they leave. The 25th screen line stays unused by WordStar. Reverse video is not checked by a test: screen dumps hold characters only.

## Findings
- No kernel or BDOS problem showed up in the tested path (open new file, type, save with ^KD, exit).
- WordStar polls the console status before reading. The autotype text of test builds was only visible to a waiting reader, so a control byte (04h) now makes status calls see it too. Real keyboard input was not affected.
- Cursor-pad keys: see below. Function keys are still dropped. Backspace sends ^H, which WordStar treats as cursor left.
- WordStar reads the keyboard with direct BIOS calls (BDOS function 50), so MP/M's console handling never sees its control keys.

## Cursor-pad keys
`conin` turns these PC keys into WordStar commands (`curskey` and `curstab` in `xios/XIOS.A86`):

| Key | Sends | Key | Sends |
|---|---|---|---|
| Up / Down | ^E / ^X | Home / End | ^Q S / ^Q D (start / end of line) |
| Left / Right | ^S / ^D | Insert | ^V (insert on/off) |
| Page Up / Page Down | ^R / ^C | Del | ^G (character at the cursor) |

For a two-character command the second one is held per console (`ckpend`) and reported as a waiting key. It does so only when the system call in progress (byte 6 of the user data area) is 50 (direct BIOS) or 6 (direct console I/O). In MP/M's line input ^S holds the console until ^Q, ^D detaches it and ^C asks to abort, so there the keys are dropped. A program that reads with BDOS function 1, 10 or 11 gets none of them. The mapping is the same for every program; one that expects other codes needs its own setting.

The `wordstar` suite presses every one of them (autotype byte 05h puts the key in the BIOS keyboard buffer) and checks the saved file, then presses some at the prompt and checks the console still works.

## Not tried
Typing on the real keyboard, editing an existing or large file (overlay and disk swapping), MailMerge, printing (no printer driver yet, ticket 11), SpelStar, running from a floppy, WordStar on console 1, two applications at once, highlighting by eye.
