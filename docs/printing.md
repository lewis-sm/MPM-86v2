# Printing

MP/M's printer is the PC's **parallel port**. In 86Box the port can write everything it receives to a file on your PC.

| MP/M printer | Port | When | Settings |
|---|---|---|---|
| 0 | **Parallel port** (LPT1, at 378h) | Always | |
| 1 | **COM1**, the first serial port | Only if you add it ([below](#com1-as-a-second-printer)) | 9600 baud, 8 data bits, 1 stop bit, no parity |

As shipped there is one printer, and the operating system leaves COM1 alone, so your programs can use it.

## Set up 86Box (once for each machine)

1. In 86Box's settings, open **Ports (COM & LPT)**.
2. Choose the **File (LPT)** device for LPT1 and configure it.
3. Choose an **Output file**, for example `printout.txt`.
4. Leave **Require STROBE signal** on. With it off, the file also collects the bytes the PC's ROM writes to the port at power-on.

Turn **Append to file if it exists** on if a new run should add to the file instead of replacing it.

Configurations that the project writes (new `build/86box*` folders and the tests) already have this, with the output in `parallel.txt` in the same folder. A configuration made earlier may not.

**When the text appears:** 86Box writes the file in blocks of about 4K. The rest arrives when you close 86Box normally. If 86Box is killed, the last block is lost.

## Set up your disk image

A disk image built earlier may send printer 0 to COM1 or throw printer output away. Close 86Box and build it again: `python tools/build_pc1640.py --hd` for the hard disk, without `--hd` for the floppy. Your files are kept.

The number of printers is a [system setting](sysgen.md). If you have a `sysgen-hd.ini` (or `sysgen-floppy.ini`) that says `printers = 2`, the build warns you that COM1 is taken as a printer. Change it to 1 there, or run the build with `--gensys`.

## Print from MP/M

| Command | What it does |
|---|---|
| `pip lst:=letter.txt` | Prints a file. |
| `spool letter.txt` | Prints a file in the background and gives you the console back. |
| Ctrl-P at the prompt | Starts copying everything on this console to the printer; Ctrl-P again stops. |

## Two consoles

MP/M gives a printer to one program at a time and releases it when that program ends (or gives it up). When two consoles want the same printer:

- `pip lst:=...` and Ctrl-P do not wait: they report that the printer is busy.
- A program that simply writes to the printer waits its turn, and its output follows the first program's without mixing.

## If the printer is not ready

MP/M sends only when the port reports not busy, selected, with paper and no error. In 86Box the **File (LPT)** device with no output file reports "no paper", so the job waits. From 86Box's source, LPT1 set to **None** reports ready, so the output would be silently lost (not tried). A real PC with no printer attached has not been tried either.

A waiting job waits for ever. The other console keeps working: type `abort pip 0` there (the program's name, then the number of the console it is on).

## COM1 as a second printer

1. Set `printers = 2` in your settings file, or run the build with `--gensys` and answer 2.
2. Build the image again.
3. In 86Box, choose the **File (COM)** device for COM1 and give it an output file of its own.

Every console still starts on printer 0. Type `printer 1` to move a console to COM1, `printer 0` to move it back, and `printer` to see which one it uses. The two printers are independent: one console can print on printer 0 while another prints on printer 1.

COM1 sends only when the other end raises the CTS line. With no device on COM1, the job waits.

## Limits

- The port addresses, and COM1's speed and data format, are fixed in the XIOS (`xios/XIOS.A86`).
- The XIOS asks a port when it is ready; it uses no interrupts. How fast it prints while another program keeps the processor busy has not been measured.
- Printer output only: the operating system does not receive from COM1 (ticket 17).
- Tested in 86Box only, not with a real printer or cable.

## Tests

`python tools/test86.py --build --suite <name>`:

| Suite | What it checks |
|---|---|
| `parallel` | The shipped system: both consoles on printer 0 (PIP, two programs wanting the printer, the busy report, Ctrl-P and the spooler), with nothing reaching COM1. |
| `serial` | Two printers: the same on COM1, and that printer 0 prints while printer 1 is held, without mixing. |
| `noprinter` | Two printers, neither port ready: jobs wait and can be aborted. |

The test program is `tests/LPTEST.A86`.

## How MP/M shares a printer

From the 2.0 source: list output (function 5) attaches the process to its default list device and sleeps while another process owns it (`03/CHARIO.CIO` `listout_entry`, `03/CONSOLE.CIO` `cioattach`); PIP and Ctrl-P use the conditional attach or its like and give up instead (`08/PIP.PLM`, `conprint_entry`). A program's printer is inherited from the console that started it. The XIOS is called with the character in CL and the printer number in DL.
