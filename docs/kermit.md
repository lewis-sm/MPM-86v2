# Kermit: files in and out over the serial port

CP/M-86 Kermit-86 2.9, built for a PC's COM1 or COM2 under MP/M-86. It moves files between the running system and any computer with a Kermit program, in either direction, and has a simple terminal mode (`CONNECT`).

A CP/M-86 Kermit is built for one machine. The `KERMIT.CMD` in the CP/M-86 collections is often the Victor 9000 / Sirius one, which does not work on a PC whatever you set. Columbia published no IBM PC version that we found, so this project supplies the PC part (`kermit/C86XPC.A86`) and builds the rest from Columbia's sources.

## Build it

1. Put Columbia's six portable sources in `build/apps/kermit`: `C86KER.A86`, `C86CMD.A86`, `C86FIL.A86`, `C86PRO.A86`, `C86TRM.A86`, `C86UTL.A86`. They are in the Kermit Project's CP/M-86 Kermit 2.9 set (<https://www.kermitproject.org/archive.html>) and are not part of this repository.
2. `python tools/build_kermit.py` writes `KERMITPC.CMD` into the same folder. `--src DIR` reads the sources elsewhere; `--out FILE` writes the program elsewhere.
3. Build the disk image as usual. The default hard-disk manifest puts that folder in user area 8.

## Use it

```
user 8
kermitpc
```

| At the `Kermit-86>` prompt | What it does |
|---|---|
| `set baud 9600` | 300 to 38400; 9600 at start (under 86Box use 1200, below) |
| `set port com2` | COM1 at start |
| `set file-type binary` | for programs and anything that is not plain text |
| `set timer on` | retry by itself after a silence (below) |
| `receive` | take files the other computer sends |
| `send name.ext` | send files (`*` and `?` work) |
| `connect` | terminal mode; Ctrl-\ then C comes back |
| `exit` | leave, and give the port back |

The line is 8 data bits, no parity, 1 stop bit, with XON/XOFF flow control. Set the other end the same. On real hardware, use a null-modem cable.

To receive: type `receive` here first, then `send` on the other computer. To send: type `receive` there first, then `send` here.

## Under 86Box: use 1200 baud

Under *Settings > Ports*, connect the first serial port to a named pipe or to serial passthrough, and point a Kermit on the host at the other side. The automated test uses a named pipe (below).

**Type `set baud 1200` first.** 86Box hands the emulated PC received bytes one *bit* time apart instead of one *character* time (`src/device/serial.c`, `serial_receive_timer`; read in the 86Box source), so at 9600 they can arrive ten times faster than on a real line and some are lost. In our runs, 9600 gave repeated packets and now and then a failed or stalled transfer; 1200 gave none, and is as hard on the PC as a real 9600 line. A real PC1640 should not need this; that has not been tried.

## The timer

Off at start: a lost packet then leaves Kermit waiting until the other end prompts it, or you type Control-C. With `set timer on`, Kermit asks or sends again by itself after the silence the other end asks for (usually 5 seconds). After `receive` it then also gives up if the sender has not started within 16 such waits (about 80 seconds). A busy second console makes the waits longer.

## On real hardware (not yet tried)

Everything here comes from reading the code and from 86Box; no real PC has run it.

- **Cable.** A null-modem cable: transmit crosses to receive, ground goes straight through. Kermit uses no hardware handshake, so three wires are enough (TxD, RxD, ground). Kermit raises DTR and RTS and ignores CTS, DSR and carrier, so a cable that loops them back on each plug does no harm. COM1 as a printer is different: it waits for CTS (see [printing](printing.md)).
- **Flow control.** XON/XOFF, in the program: it sends XOFF when its 1024-byte receive buffer is three-quarters full and XON again at a quarter. The other Kermit must have XON/XOFF on, or be slow enough not to need it. With no hardware handshake, the other end must not send faster than the PC takes bytes in.
- **Speed.** 300, 1200, 2400, 4800, 9600, 19200 and 38400 (`set baud`), 8 data bits, no parity, 1 stop bit. The receive interrupt does little, but a busy second console and a slow PC1640 (8 MHz 8086) may lose bytes at 19200 or more: start at 9600 and move up only if no packet is repeated. The program does not turn on a 16550's FIFO.
- **Ports.** COM1 is 3F8h on IRQ4 and COM2 is 2F8h on IRQ3, taken over while Kermit runs and put back at `exit`. A PC1640 has one serial port; COM2 needs a second card at 2F8h on IRQ3.
- **Packet size and errors.** Kermit checks each packet and asks for it again if it is damaged, so a noisy line costs speed, not correctness. If a transfer keeps stalling, lower the speed first, then try `set timer on`.
- **What to report.** Whether 9600 works without repeated packets on a real PC1640 or M24 (86Box cannot show it, see above), and the highest speed that stays clean.

## Limits

- The console must be an H19 terminal (the setting as shipped). On a console switched to `term vt100` the screen is garbled.
- Control-C and `ABORT` do not stop `KERMITPC`: while it holds the serial interrupt it marks itself as not to be aborted. Leave with `exit`. During a transfer, Kermit's own Control-C cancels it.
- A lost packet can leave a transfer waiting; Control-C cancels it.
- With two printers generated (`docs/printing.md`), the second printer is on COM1: do not print to it while Kermit uses COM1.

## Test

`python tools/test86.py --suite kermit --build` boots a floppy in 86Box with a host Kermit (`tests/kermit_host.py`) on COM1, at 1200 baud: a 4096-byte file with every byte value goes in and comes back unchanged, text passes both ways in `CONNECT`, and `ABORT` from the second console is refused. `--suite kermit2` does the transfers on COM2 with the timer on; the host goes silent once each way and checks that the PC speaks up by itself after the 5 seconds asked for. Both need the six sources above, and the test window left alone (typing in it types into the emulated PC). Other speeds and real hardware have not been tested; a PC1640 has one serial port, so COM2 there needs a second card.

## Under MAME

The `kermit` suite also passes on MAME's PC1640 (`tools/test86.py --emulator mame --suite kermit`), at 1200 baud: MAME's null modem on the serial port has a baud rate of its own that must match the program's, and the harness sets it. 9600 is not tried there. Details in [research/mame.md](research/mame.md).
