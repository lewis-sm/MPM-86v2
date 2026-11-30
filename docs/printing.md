# Printing

MP/M's printer 0 is the PC's first serial port, **COM1**: 9600 baud, 8 data bits, 1 stop bit, no parity. In 86Box the port can write everything it receives to a file on your PC.

## Set up 86Box (once for each machine)

1. In 86Box's settings, open **Ports (COM & LPT)** and choose the **File (COM)** device for COM1.
2. Configure the device and choose an **Output file**, for example `printout.txt`. Turn **Append to file if it exists** on if a new run should add to the file instead of replacing it.

Configurations that the project writes (new `build/86box*` folders and the tests) already have this, with `serial.txt` in the same folder. A configuration made before printing was added does not.

A disk image built before printing was added throws printer output away. Close 86Box and build it again: `python tools/build_pc1640.py --hd` for the hard disk, without `--hd` for the floppy. Your files are kept.

**When the text appears:** 86Box writes the file in blocks of about 4K. The rest arrives when you close 86Box normally. If 86Box is killed, the last block is lost.

## Print from MP/M

| Command | What it does |
|---|---|
| `pip lst:=letter.txt` | Prints a file. |
| `spool letter.txt` | Prints a file in the background and gives you the console back. |
| Ctrl-P at the prompt | Starts copying everything on this console to the printer; Ctrl-P again stops. |
| `printer` | Shows this console's printer number. There is only printer 0. |

## Two consoles, one printer

MP/M gives the printer to one program at a time and releases it when that program ends (or gives it up).

- `pip lst:=...` and Ctrl-P do not wait: they report that the printer is busy.
- A program that simply writes to the printer waits its turn, and its output follows the first program's without mixing.

## If nothing is connected

The port sends only while the other end signals that it is ready (the CTS line). With no device on COM1, a print job waits for ever. The other console keeps working: type `abort pip 0` there (the program's name, then the number of the console it is on).

## Limits

- One printer, on COM1. The parallel port is not supported yet. If 86Box captures it to a file, turn on **Require STROBE signal**, or the file collects the bytes the PC's ROM writes to the port at power-on.
- The speed and data format are fixed in the XIOS (`xios/XIOS.A86`, `com1` and `baud9600`).
- The XIOS asks the port when it is ready; it uses no interrupts. How fast it prints while another program keeps the processor busy has not been measured.
- Only output: the serial port cannot receive (ticket 17).
- Tested in 86Box only, not with a real printer or cable.

## Tests

`python tools/test86.py --build --suite serial` prints from both consoles and checks the captured file: PIP, two programs wanting the printer at once, the busy report, Ctrl-P and the spooler. `--suite noprinter` leaves COM1 empty and checks that the job can be aborted. The test program is `tests/LPTEST.A86`.

## How MP/M shares the printer

From the 2.0 source: list output (function 5) attaches the process to its default list device and sleeps while another process owns it (`03/CHARIO.CIO` `listout_entry`, `03/CONSOLE.CIO` `cioattach`); PIP and Ctrl-P use the conditional attach or its like and give up instead (`08/PIP.PLM`, `conprint_entry`). The XIOS is called with the character in CL and the printer number in DL.
