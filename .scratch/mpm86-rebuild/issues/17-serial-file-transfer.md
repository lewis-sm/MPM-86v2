# 17: Serial communication program for receiving files (quality of life, later)

**What to build:** A working way to move files into the running system through a serial port, on the emulator or on a physical machine. Needs (1) an XIOS serial driver (COM1/COM2, 8250/16450 UART, polled or interrupt driven) exposed through the MP/M list/aux devices, and (2) a communication program that receives (and ideally sends) files, using a simple protocol such as XMODEM (checksum/CRC) so any modern terminal program can be the other end. Check what DRI/era CP/M-86 transfer programs exist and whether one can be run unchanged; otherwise write one in ASM86/PLM86. 86Box can map a serial port to a host TCP socket or named pipe, so the test can be unattended; document the real-hardware settings too.

**Blocked by:** 08, 11 (shares the device/driver groundwork)

**Status:** needs-triage

**Priority:** low

- [ ] Serial driver in the XIOS, tested with a loopback or the emulator's socket
- [ ] A receive program that stores a transferred file on A: with a correct byte count and content
- [ ] Unattended host test: send a binary file over the emulator's serial port, compare the file read back from the image
- [ ] Notes on baud rate, cabling and flow control for physical hardware
