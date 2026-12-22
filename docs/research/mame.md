# MAME as a second emulator (ticket 24, 2026-12-22)

The PC1640 images boot and pass the suites under MAME (first 0.271, then rerun on 0.289 with every image rebuilt; `pc1640` driver, `src/mame/amstrad/pc1512.cpp`), a second emulator written independently of 86Box. `tools/test86.py --emulator mame` runs them. MAME and its ROM sets are the owner's and are not part of the repository (MAME is free software, but its ROM sets are not, and nothing here redistributes either); point `MPM_MAME` at `mame.exe`, or put it on the PATH or in `vendor/mame`. Its `roms` folder must be beside `mame.exe`.

## What it needs

| Piece | MAME's name | Notes |
|---|---|---|
| machine | `pc1640` | the Amstrad ROM set `pc1640.zip` (BIOS 8809) and `pc1640_iga.zip` (the video chip); `mame -verifyroms pc1640` says "good" |
| floppy drives | built in: two 5.25" 360K | drive B: is an option, `-ic112:1 525dd` |
| hard disk | `-isa1 hdc -hard1 FILE` | the "Fixed Disk Controller Card", ROM set `isa_hdc.zip`. The driver's own card, `wdxt_gen`, needs a ROM set (`wdxt_gen`) that the owner's `roms` folder does not have |
| keyboard, video, serial, parallel | built in | |

A bare boot: `mame pc1640 -rompath ROMS -flop1 mpm86-pc1640.img -window`. The floppy image is used as it is, and MAME writes into the file as it runs, so the harness can watch for the end marker as it does for 86Box.

## The hard disk is a CHD

MAME takes a hard disk as a CHD (its own container), as `.chd`, `.hd`, `.hdv`, `.2mg` or `.hdi`. Two things follow:

- A plain `.hd` copy of our image boots the loader, which then says "The File MPM.SYS Not Found On This Disk": MAME gives a raw file a geometry of its own. The image has to go into a CHD with the machine's geometry: `chdman createhd -i IMAGE -o x.chd -c none --chs 615,4,17 -ss 512` (615 cylinders for the 20 MB disk; the heads come from the profile's `hd_heads`). That boots.
- MAME writes into the uncompressed CHD as it runs, but `chdman` cannot open the file while MAME has it (permission denied). So the harness cannot watch an HD run for its end marker: it runs MAME for the suite's timeout in emulated time (`-seconds_to_run`; MAME with `-video none -nothrottle` is 6 to 7 times faster than the clock, so a 400 s suite takes about a minute), lets it exit, extracts the CHD (`chdman extracthd`) into the plain image and judges that.

`--run` on an HD image under MAME opens the conversion copy (`build/run-pchd/test.chd`), not the real image: what you do on the disk is not in the image.

## Results

All with the unchanged XIOS. The first pass (0.271) used images built 17 to 21 December; the second (0.289, 2026-12-22) rebuilt the utils and HD suite images first. Both give the same results, except that `utils` passes completely on fresh images. The differences below are the same on 0.289: the blank-NVRAM clock still starts at 1980 and the printer status still reads 5Fh (busy).

| Suite | MAME | Time on MAME | 86Box |
|---|---|---|---|
| concurrency, consoles, consoles16, statusrow, statusrow16, terminal, sysgen, maxmem, noprinter | PASS | 20 to 60 s | PASS |
| utils | PASS (on the old image, 0.271: all but GENDEF, GENSYS (pointer) and MPMLDR (pointer), which fail the same way on 86Box with that image: it was older than the checks) | 79 to 84 s | 465 s |
| hdboot, hdfull, hddrives, hdpersist | PASS | 64 to 101 s | PASS |
| parallel | cannot run (below) | | PASS |
| timing, kermit | PASS (COM1 over TCP, 1200 baud: see below) | 169 s (real speed), 54 s | PASS |
| serial | the serial printer prints; the suite cannot pass because half of it prints on the parallel port | | PASS |
| kermit2 | cannot run: the driver has one serial port | | PASS |
| realkeys, realkeys16 | not applicable: the keys go to 86Box's window | | PASS |
| wordstar, wsshare, dbase, zork | not tried: need the user's applications and a build (Docker) | | |

The concurrency and consoles suites passing on a second emulator is the point of the ticket: the 8259 interrupts, the 8253 timer, the floppy and hard-disk controllers, the EGA text modes and the keyboard-less autotype all behave the same, so none of the XIOS's results depend on a quirk of 86Box.

## Differences from 86Box, and whose they are

1. **A blank NVRAM starts the clock at 1 January 1980 (fixed in the harness).** `TOD` showed `Tue 01/01/80 00:00:55` in the `hdfull` suite on MAME. The XIOS (`pcclock`, `xios/XIOS.A86`) was right: it takes the BIOS's date (INT 1Ah functions 4 and 2), and MAME's PC1640 BIOS answered with 1980-01-01 00:00:00 (century 19, year 80). The XIOS's saved copy of the answer, read from memory, showed it. The suites start MAME with an empty NVRAM folder each time (`-nvram_directory` in the run's own folder, `-nonvram_save`), and the clock chip (MC146818) then holds that date instead of the host's; a run on MAME's own, already used, NVRAM folder gives the host's date and `TOD` shows it. 86Box sets the chip from the host's clock. The harness now loads `tests/mame_clock.lua` (`-autoboot_script`), which writes the host's date and time into the chip's registers in the first frame; after that the BIOS answers with the host's date and `hdfull` checks `TOD` against it as it does on 86Box.

   Two earlier explanations were wrong and are recorded so they are not tried again. (a) The century byte (register 32h reads 0): the BIOS does not use it; function 4 (disassembled from the ROM, `pc1640.zip` 8809, at FC00:0E40) takes the century from the year, 20h below year 80h and 19h from it up. A XIOS fallback for a zero century was tried and reverted: it changed nothing. (b) A failing clock call: a trace in MAME's debugger first seemed to show function 2 returning with the carry set and zeros, but that was the return from the handler's first inner call, not from the handler. The BIOS's shared wait for the chip's update-in-progress bit (FC00:0EA3) succeeds.

2. **The parallel port is always busy, and that is MAME's polarity, not ours.** The driver reads the status port without inverting the busy line (`m_centronics_busy << 7`, `pc1512.cpp`), so bit 7 is 0 ("busy") whatever the printer does, and the XIOS's list driver (it waits for 80h, "not busy", before it sends a character) waits for ever: `PIP LST:` never finishes. Cause: the emulator. The PC1640's own BIOS print routine (INT 17h, at FC00:0EBA, disassembled from the ROM) polls the status port and treats bit 7 SET as ready, as an IBM PC does, so the BIOS would wait for ever on MAME's port too, and our XIOS agrees with the BIOS. A real PC1640 is not tried. `noprinter` passes because its purpose, a printer that is not ready, is what MAME shows. The `parallel` suite is switched off for MAME.
3. **Floppy and hard disk speed.** MAME's disk timing differs from 86Box's, and with `-nothrottle` it runs 6 to 7 times faster than the clock (86Box runs at the clock). The suites' own timeouts are in emulated seconds, so they hold. Nothing in them depended on the speed: the timing suite's serial figures are 86Box's and were not run.
4. **Second floppy drive and printer are options.** `-ic112:1 525dd` adds drive B:; `-centronics printer -prin FILE` writes what the program prints to FILE, which must exist.
5. **The raw hard-disk geometry** and the **CHD that `chdman` cannot read while MAME runs** (above) are MAME's way of holding disks, not ours.

None of the five is a known fault of the XIOS.

## The serial port (`timing`, `kermit`)

MAME's serial slot takes a null modem (`-rs232 null_modem -bitb socket.127.0.0.1:PORT`): MAME connects to a TCP port, so the harness listens (`SocketLine` in `tests/kermit_host.py`, which `Pipe` uses in place of 86Box's named pipe) and writes what arrives to `serial.txt`. The same host code then runs both suites.

- **The null modem has a baud rate of its own (9600 by default), and the program's must match it.** `timing` (`tests/TIMING.A86`) and Kermit run at 1200, the XIOS's serial printer at 9600. At 1200 against 9600 the host received `00 80 80 80` for each `T`, and Kermit's packets never arrived. `tests/mame_clock.lua` sets the null modem's two baud settings (`user_value` of `RS232_TXBAUD` and `RS232_RXBAUD`) from `MPM_MAME_BAUD`, which the harness sets (1200 for those two suites).
- `timing` passes at real speed (it must not be run with `-nothrottle`): the bytes come 10 s apart, and 70 s of MP/M time took 70.12 s of wall clock, so the timer tick is accurate on MAME too.
- `kermit` passes completely (send, receive, ABORT, CONNECT in both directions) at 1200 baud. 86Box needs 1200 because it delivers received bytes a bit time apart (`docs/kermit.md`); MAME's null modem needs it because of the setting above. Whether Kermit would also work at 9600 on MAME is not tried.
- `serial` prints the file on the serial printer correctly (the first two of its checks pass, with the output byte for byte as expected), but the suite also prints on the parallel port, so it cannot pass on MAME. `kermit2` needs COM2, and the PC1640 driver has one serial port.

## The Epson FX-80 on the parallel port (tried, no help)

The suggestion was that a real printer device (`-centronics fx80`, an Epson FX-80 with its ROMs, which the owner's `roms` folder has as `epson_fx80.7z`) might give the port honest busy signals where the plain `printer` device only captures raw output. It does not, on MAME 0.289:

- With the FX-80 the status port reads `FFh` instead of the plain printer's `5Fh`. Bit 7 (busy, read without the inversion) is now 1, but bit 5, paper out, is 1 too, and the XIOS also needs that clear, so it waits for ever just the same.
- The device is an unfinished firmware-level emulation (`src/devices/bus/centronics/epson_fx80.cpp`): its `input_strobe` and `input_init` do nothing, its input ports are empty, the status and ACK lines are not wired to its CPUs, and it has no printout file, so there is nothing to capture. (Its `printer` image option exists only on the plain printer device.) It cannot show the busy signals a real printer would.
- The other Epson models in the slot list (`ap2000`, `lx800`, `ex800`, `jx80`, `rx80`, `lx810l`) need ROM sets the owner's folder does not have, and `covox` reads `FFh` as well.
- A Lua read tap on port 378h/379h to invert bit 7 was tried (`install_read_tap`): the tap is called but its return value does not replace the data in this MAME, and there is no Lua way to replace a read handler in the CPU's I/O space. So there is no workaround from the test side; the `parallel` suite stays off for MAME until MAME's driver reports the busy line the right way round.

## The Olivetti M24 (information only)

MAME 0.289 has an `m24` driver (`src/mame/olivetti/m24.cpp`, ROM set `m24` with `cga_m24`, `m24_kbd` and `m24_z8000`), but marks it `preliminary`, so what follows is for information, not a validated result. `--emulator mame --machine m24` runs the floppy images:

- The M24 BIOS stops at "Select Alternate CPU (y/n)?" (the optional Z8000 board) and waits for a key. `tests/mame_m24.lua` presses `n` after 25 s of emulated time (MAME's natural keyboard); with it the image boots to `0A>`.
- Passing: concurrency, consoles, consoles16, statusrow, statusrow16, terminal, sysgen, maxmem, noprinter, utils (utils and statusrow16 on freshly built images), each in 24 to 69 s.
- Not set up: the hard disk (the driver has no internal controller; a `hdc` card is an ISA option and is untried), the printer, and the clock (the XIOS reads the M24's clock chip itself and only `hdfull` checks the date).

## Not done

- The 286 and 386 ATs (`ibm5170` is in the folder; its BIOS needs the CMOS set up, which the harness does for 86Box in `at_cmos`).
- The M24 hard disk and clock.
- The `serial`, `parallel` and `kermit2` suites, which need MAME's parallel port to report the busy line correctly or a second serial port (an ISA serial card in the driver's slots is untried).
