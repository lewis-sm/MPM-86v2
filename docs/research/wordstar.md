# WordStar 3.30 on MP/M-86 (ticket 20), 2026-11-26

WordStar 3.30 for CP/M-86 runs on our system under 86Box: it opens a new file, shows its menus and status line, takes text, and saves the file to the hard disk.

## The copy used
User-supplied, in `vendor/apps/wordstar/` (git-ignored): WinWorld "WordStar 3.30 for CPM-86 (files)", 7z, SHA-256 `f90021c1f65ddac429fc34793e1b99afac852430ac81f185fa096fc5ea035842`. WordStar is MicroPro's proprietary software; its own notice forbids copying without authorisation, and we know of no licence for the download. Using it is the user's decision. Neither it nor images that contain it are committed or published.

It is the generic, uninstalled release (`WSU.CMD`, serial `WS9999XX`) with MicroPro's installer `WINSTALL.CMD` 2.01 and its data file `WS.INS`.

## Use it
1. `python tools/install_wordstar.py` runs `WINSTALL.CMD` under emu2 and writes `build/apps/wordstar/` (`WS.CMD` and the overlays).
2. `python tools/build.py --hd` puts them on the hard-disk image (installed applications are included without being asked for).
3. Boot it (`docs/NEXT.md`) and type `ws myfile.txt`, on either console or both. Each console keeps its documents in its own user area (console 0 in user 0, console 1 in user 1).
4. Test: `python tools/test86.py --hd --suite wordstar --build`, and `--suite wsshare` for two copies at once.

## Two copies at once
MP/M-86 opens a file locked to one process unless told otherwise, so a second WordStar stopped with `Bdos Err on A: File Currently Open, function 15, File: WSMSGS.OVR` (found by hand, 2026-11-27). A file with both the **read-only** and **system** attributes in user 0 is opened read-only and shared instead, and is found from every user area (`func15` / `OPENX` in the BDOS source, `01/FILE4.BDO`). `install_wordstar.py` lists the program files in `.shared`, and `build.py --add` sets both attributes on them. On a running system `SET` should do the same (not tried with these files). `DIR` does not list system files. Two copies editing the *same* document are still refused, as they should be.

### Disk reset denied
With both copies running, opening a document printed `Disk reset denied, Drive A: Console n Program WS` (found by hand, 2026-11-27). WordStar resets the disk there, and MP/M refuses a reset of a **removable** drive while another process has files open on it (`DISKRESET`, `01/FILE4.BDO`). The BDOS takes a drive for removable unless bit 15 of the check size in its disk parameter block is set; ours had 0. `xios/PCHD.DEF` now marks the hard disk permanent (GENDEF's eleventh parameter), which gives 8000h. The floppy drives stay removable, so on a floppy system the message is correct MP/M behaviour. `wsshare` runs `dskreset a:` on one console while the other edits.

## Terminal
The installer's menu has, among others, ADM-3A, DEC VT-100, Hazeltine and Heath/Zenith H89/19. We chose the H19: a small superset of VT52, so one decoder serves both. The installed `WS.CMD` holds a 24 x 80 screen and these sequences, and no start-up or exit strings:

| Sequence | Use |
|---|---|
| ESC Y row col (each + 32) | cursor position |
| ESC K | erase to end of line |
| ESC L / ESC M | insert / delete line |
| ESC p / ESC q | highlight on / off |

`conout` in `xios/CONOUT.A86` handles these and a few more VT52/H19 codes (listed in its comment); the `terminal` suite checks the screen they leave. The 25th screen line stays unused by WordStar. Reverse video is not checked by a test: screen dumps hold characters only.

## Findings
- No kernel or BDOS problem showed up in the tested path (open new file, type, save with ^KD, exit).
- WordStar polls the console status before reading. The autotype text of test builds was only visible to a waiting reader, so a control byte (04h) now makes status calls see it too. Real keyboard input was not affected.
- Cursor-pad keys: see below. Function keys are still dropped. Backspace sends ^H, which WordStar treats as cursor left.
- WordStar reads the keyboard with direct BIOS calls (BDOS function 50), so MP/M's console handling never sees its control keys.

## Cursor-pad keys
`conin` turns these PC keys into WordStar commands (`curskey` in `xios/CONOUT.A86`, `curstab` in `xios/CONDATA.A86`; a VT100 console sends other codes, `docs/terminal.md`):

| Key | Sends | Key | Sends |
|---|---|---|---|
| Up / Down | ^E / ^X | Home / End | ^Q S / ^Q D (start / end of line) |
| Left / Right | ^S / ^D | Insert | ^V (insert on/off) |
| Page Up / Page Down | ^R / ^C | Del | ^G (character at the cursor) |

For a two-character command the second one is held per console (`ckpend`) and reported as a waiting key. It does so only when the system call in progress (byte 6 of the user data area) is 50 (direct BIOS) or 6 (direct console I/O). In MP/M's line input ^S holds the console until ^Q, ^D detaches it and ^C asks to abort, so there the keys are dropped. A program that reads with BDOS function 1, 10 or 11 gets none of them. The mapping is the same for every program; one that expects other codes needs its own setting.

### Known problem: Num Lock and the separate cursor keys (2026-11-27)
After toggling Num Lock, a separate cursor key can type its number-pad digit (Down types `2`). From the 86Box source (not reproduced by us): 86Box sends those keys as E0 + the keypad code and adds a "fake shift" only when **its own** Num Lock flag is on (`kbd_adddata_process`, `device/kbc_xt.c`; table `scancode_pc200`). The PC1640 BIOS keeps a second flag, and when the two disagree the BIOS stores the digit.

**Do not read port 60h from our INT 09h handler** to spot the E0. In 86Box's PC1640 every read of port 60h takes the next byte off the keyboard queue (`kbd_read`, `machine/m_amstrad.c`), so the key after the E0 is lost and the separate keys stop working. Tried and removed. Telling the two sets of keys apart therefore needs our own INT 09h driver that replaces the BIOS one and reads each byte once. Planned as a separately loaded driver, ticket 25; reproduced with real keys and analysed in `docs/research/keyboard-drivers.md` (2026-12-21: only the PC1640 is affected, and a build-time XIOS module is recommended over a loaded driver).

The `wordstar` suite presses every one of them (autotype byte 05h puts the key in the BIOS keyboard buffer) and checks the saved file, then presses some at the prompt and checks the console still works.

## Not tried
Typing on the real keyboard, editing an existing or large file (overlay and disk swapping), MailMerge, printing (no printer driver yet, ticket 11), SpelStar, running from a floppy, two different applications at once, highlighting by eye.
