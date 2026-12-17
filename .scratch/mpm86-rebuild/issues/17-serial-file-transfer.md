# 17: Serial communication program for receiving files (quality of life, later)

**What to build:** A working way to move files into the running system through a serial port, on the emulator or on a physical machine. Needs (1) an XIOS serial driver (COM1/COM2, 8250/16450 UART, polled or interrupt driven) exposed through the MP/M list/aux devices, and (2) a communication program that receives (and ideally sends) files, using a simple protocol such as XMODEM (checksum/CRC) so any modern terminal program can be the other end. Check what DRI/era CP/M-86 transfer programs exist and whether one can be run unchanged; otherwise write one in ASM86/PLM86. 86Box can map a serial port to a host TCP socket or named pipe, so the test can be unattended; document the real-hardware settings too.

**Blocked by:** 08, 11 (shares the device/driver groundwork)

**Status:** done in 86Box (2026-12-17), except a try on real hardware (the last box)

## Comments
- 2026-12-11: Columbia's CP/M-86 Kermit-86 2.9 with our own PC machine module (`kermit/C86XPC.A86`, `tools/build_kermit.py`, `--suite kermit`). The receive interrupt is in the program, as CP/M-86 Kermits do it, not in the XIOS: MP/M-86 gives a transient program no call to read a serial device. At 9600 baud about one run in three failed or stalled under 86Box: it delivers received bytes a bit time apart, not a character time, so bytes are lost (`docs/kermit.md`). At 1200 baud on the PC the suite passes with no packet repeated, both directions and CONNECT. `--suite kermit2` passes on COM2 with `set timer on` (retry after the 5 s asked for, `clckrt` calibrated to 24). Open: real hardware, the owner's own use.

**Priority:** low

- [x] Serial driver in the XIOS, tested with a loopback or the emulator's socket: the XIOS drives COM1 as list device 1 (polled, 9600 8N1, waits for CTS; `--suite serial`). Input is not exposed through the XIOS: MP/M-86 gives a transient program no call to read a serial device, so Kermit owns the port with its own receive interrupt (2026-12-11 comment)
- [x] A receive program that stores a transferred file on A: with a correct byte count and content: Kermit-86 (`docs/kermit.md`), both directions; the suite compares the 4096-byte file read back from the image
- [x] Unattended host test: send a binary file over the emulator's serial port, compare the file read back from the image: `--suite kermit` (COM1) and `--suite kermit2` (COM2), 86Box only (the PCE build here has no serial input)
- [ ] Kermit tried on a real PC (PC1640 or M24) with a null-modem cable, at 9600 baud and above (86Box delivers serial input too fast above 1200 baud, `docs/kermit.md`), and the notes in `docs/kermit.md` corrected from what happens
- [x] Notes on baud rate, cabling and flow control for physical hardware: `docs/kermit.md`, "On real hardware" (written from the code; untried on a real PC)
- 2026-12-13: status line brought up to date. `--suite kermit` (COM1) and `--suite kermit2` (COM2, timer on) pass on the PC1640 and the M24.
