# The console terminals: H19/VT52 and VT100

Full-screen programs move the cursor and clear parts of the screen by sending codes written for a particular terminal. Each MP/M console acts as one of two:

| Terminal | Use it for |
|---|---|
| **H19** (Heath/Zenith H89/19, which includes **VT52**) | Software set up for an H19 or VT52, such as WordStar and dBASE II as this project installs them. The shipped setting. |
| **VT100** (**ANSI**) | Software that expects a VT100 or "ANSI" screen. |

## Choose the terminal

**At the prompt**, for this console only:

```
term vt100
term h19
```

`term ansi` and `term vt52` mean the same. The console keeps the terminal until you change it again or restart; the other consoles are not affected.

**At start**, for all consoles: the `terminal` [system setting](sysgen.md) (`H19` or `VT100`), then build the image again.

**From a program:** send `ESC <` to change from H19 to VT100, and `ESC [ ? 2 l` to change from VT100 to H19/VT52.

Install each program for the terminal its console will use. Changing the terminal resets colours, other attributes, the scroll region and the saved cursor; the screen and cursor stay.

## Both terminals

The screen is 80 columns by **25** lines (24 when the system is generated with `statusline = Y`, the default, see [system settings](sysgen.md): the bottom row is then kept for the status line and no code reaches it). Return, line feed, backspace and tab do what you expect; the bell is silent; form feed clears the screen.

## H19 / VT52

| Codes | Effect |
|---|---|
| `ESC A` `B` `C` `D` | Cursor up, down, right, left |
| `ESC H`, `ESC E` | Cursor home; clear the screen and home |
| `ESC Y` row column | Move the cursor (each value plus 32) |
| `ESC I` | Up a line, scrolling down at the top |
| `ESC J`, `ESC K` | Erase to the end of the screen, of the line |
| `ESC L`, `ESC M` | Insert a line, delete a line |
| `ESC p`, `ESC q` | Reverse video on, off |
| `ESC Z` | Identify: the terminal answers `ESC / K` |
| `ESC <` | Become a VT100 |

Other sequences are ignored, among them `ESC x` and `ESC y` (H19 modes) and anything starting `ESC [`.

## VT100 / ANSI

In the table, `n` and `m` are numbers; a missing one means 1.

| Codes | Effect |
|---|---|
| `ESC [ n A` `B` `C` `D` | Cursor up, down, right, left |
| `ESC [ n E`, `F` | To the start of a line below, above |
| `ESC [ n G`, `ESC [ n d` | To column n, to row n |
| `ESC [ n ; m H` (or `f`) | To row n, column m |
| `ESC D`, `ESC E`, `ESC M` | Down a line, to the next line, up a line; scrolling at the edge of the region |
| `ESC [ n J`, `ESC [ n K` | Erase: 0 or nothing = to the end, 1 = from the start, 2 = all (screen, line) |
| `ESC [ n L`, `ESC [ n M` | Insert lines, delete lines |
| `ESC [ n @`, `P`, `X` | Insert, delete, erase characters |
| `ESC [ n ; m r` | Scroll region: rows n to m (no numbers: the whole screen) |
| `ESC 7`, `ESC 8` (or `ESC [ s`, `u`) | Save and restore the cursor and attributes |
| `ESC [ ... m` | Attributes: 0 normal, 1 bold, 5 blink, 7 reverse, 22 25 27 off; colours 30-37 text, 40-47 background, 39 49 default |
| `ESC ( 0`, `ESC ( B` | Line drawing on, off (`ESC )` with Ctrl-N and Ctrl-O for the second set) |
| `ESC [ ? 7 h` / `l` | Wrap at the right edge on (the start setting) / off |
| `ESC [ ? 6 h` / `l` | Rows count from the scroll region / from the top |
| `ESC [ ? 25 h` / `l` | Show / hide the cursor |
| `ESC [ ? 1 h` / `l` | Cursor keys send `ESC O` x / `ESC [` x |
| `ESC [ 6 n`, `ESC [ 5 n` | Report the cursor position, the status |
| `ESC [ c`, `ESC Z` | Identify: the terminal answers `ESC [ ? 1 ; 0 c` |
| `ESC c` | Reset the terminal and clear the screen |
| `ESC [ ? 2 l` | Become an H19/VT52 |

A character written in column 80 leaves the cursor there; the next one starts the following line.

### Where it differs from a real VT100

- 25 lines, not 24 (unless the status line keeps row 25). A program that assumes 24 leaves the last line unused, or scrolls a line later than it expects.
- Tab stops are every 8 columns; setting them (`ESC H`, `ESC [ g`) is ignored.
- Underline is not shown. Erasing uses the normal colours, not the current background.
- No 132 columns, double-width or double-height lines, smooth scrolling, whole-screen reverse, or application keypad (`ESC =` is ignored).
- Form feed clears the screen.

## Keys

| Key | H19 console sends | VT100 console sends |
|---|---|---|
| Up, Down, Right, Left | WordStar's ^E ^X ^D ^S | `ESC [ A` `B` `C` `D` |
| Home, End | ^Q S, ^Q D | `ESC [ H`, `ESC [ F` |
| Insert, Delete | ^V, ^G | `ESC [ 2 ~`, `ESC [ 3 ~` |
| Page Up, Page Down | ^R, ^C | `ESC [ 5 ~`, `ESC [ 6 ~` |
| F1 to F3 | `ESC P` `Q` `R` (the H19's blue, red and gray keys) | `ESC O P` `Q` `R` (PF1 to PF3) |
| F4 | `ESC S` (the H19's f1) | `ESC O S` (PF4) |
| F5 to F8 | `ESC T` `U` `V` `W` (the H19's f2 to f5) | nothing |

On the Olivetti M24 the BIOS gives Insert, Home, Delete and End other scan codes (56h to 59h); the M24 build adds them to the table above, Page Up and Page Down are not available there (`docs/research/olivetti-m24.md`).

These keys reach a program only when it reads single keys: direct console or BIOS input, and, on a VT100 console, also ordinary console input (function 1). At the MP/M prompt they do nothing.

## What has been tried

Tested in 86Box with test text and a test program (`python tools/test86.py --build --suite terminal`; `sysgen` covers consoles starting as VT100s). A user-supplied spreadsheet program (SC2), installed for ANSI, displays correctly on a VT100 console, its arrow keys work and it saves and loads files; its function keys do not work yet. A program that writes straight into the PC's screen memory does not use these codes at all, and under MP/M may write onto another console's screen.

The code is `xios/CONOUT.A86` with its tables in `xios/CONDATA.A86`; the `term` command is `xios/TERM.A86`.
