# 29: VT100/ANSI and VT52 terminals, chosen for each console

**What to build:** Each console acts as one of two terminals: Heath H19 (which includes VT52; what we had) or VT100/ANSI. A program that expects either can run, on one console each if need be. Owner's choice (2026-11-30): a mode per console inside the XIOS, not a loadable driver and not separate XIOS versions.

**Blocked by:** None

**Status:** done (2026-12-02)

## Design

- Terminal code in its own XIOS source file, with the screen operations shared by both modes.
- Needed because the two give `ESC D`, `ESC E`, `ESC H` and `ESC M` different meanings.
- Startup mode is a system setting of ours (not a GENSYS question); H19 stays the shipped one.
- Switching at run time: `ESC <` to VT100, `ESC [ ? 2 l` to H19/VT52, and a `TERM` command.

## Acceptance

- [x] VT100: cursor movement, erasing, insert and delete, colours and other attributes
- [x] VT100: scroll region, save and restore cursor, line drawing, wrap delayed after column 80
- [x] Keyboard sends VT100 codes in that mode; H19 mode keeps the WordStar keys
- [x] Replies to the cursor position and identify requests; H19/VT52 identify and reverse line feed
- [x] Settings entry, `TERM` command, documentation
- [x] 86Box tests; `wordstar` still passes
- [x] Owner has tried a program that needs VT100

## Comments
- 2026-12-01: built (`xios/CONOUT.A86`, `CONDATA.A86`, `TERM.A86`; `docs/terminal.md`). 86Box: `terminal` (H19, VT100, console 1 staying H19, replies, keys, attributes), `sysgen` (starts as VT100), `utils`, `consoles`, printing, hard-disk suites and WordStar pass. Left: a real VT100 program from the owner. Not done on purpose: tab stops, underline, 24-line screen, 132 columns, application keypad.
- The `utils` suite's floppy ends with its 64 directory entries full (one spare for DONE.TXT): it leaves `LPTEST.CMD` off, and a new file on that floppy needs another one left off.
- 2026-12-02: owner installed SC2 (a spreadsheet) for ANSI in user area 3, and with `term vt100` its screen displays correctly. Not reported or tried: its keys, saving files, two consoles at once.
