# MP/M-86 rebuild for the Amstrad PC1640

A reproducible rebuild of **MP/M-86 2.0**, Digital Research's 1981 multi-user, multitasking operating system for the Intel 8086, from its original source code, with a new hardware layer written for the **Amstrad PC1640** (an 8086 IBM-PC compatible from 1987). The result boots from a floppy-disk image and from a hard-disk image under the 86Box emulator, shows the MP/M-86 prompt, and runs several programs at the same time on two consoles.

This is a hobby/preservation project. It is not affiliated with Digital Research, DRDOS Inc., Amstrad or Intel.

## What MP/M-86 is

CP/M-86 was a single-user operating system. MP/M-86 added real multitasking and multiple terminals: several programs run at once, each user (or console) has a prompt of its own, and background programs keep running while you work. In this build the machine has two consoles on the one PC screen. You switch between them with **Alt-F1** and **Alt-F2**, and each keeps its own screen and its own prompt (`0A>` and `1A>`).

## What works today

- **Rebuild from source.** The kernel modules, the loader, the resident system processes and every command-line utility in the User's Guide (DIR, TYPE, PIP, ED, STAT, SUBMIT, the ASM86 assembler, the DDT86 debugger, ...; [the list](docs/utilities.md)) are assembled and compiled from the Digital Research source with the period tools (Digital Research's ASM86 and GENCMD, Intel's PL/M-86). The stock modules are rebuilt byte for byte against Digital Research's shipped binaries where the original files exist.
- **A new XIOS for the PC1640.** MP/M-86 asks the machine-specific layer (the XIOS) to do all hardware work. Ours drives disks through the PC BIOS, runs the system tick at 50 Hz, writes straight to the video memory for fast screens, and takes keyboard input through the BIOS.
- **Two boot media.**
  - A 360 KB floppy-disk image (drive A: and B:).
  - A 20 MB hard-disk image (615 cylinders, 4 heads, 17 sectors), with a boot sector, a partition table entry and a CP/M-86 file system. On the hard-disk system A: and B: are the floppy drives and C: is the hard disk, where each console starts (`0C>`, `1C>`). The PC tries drive A: first when it starts, so put a data floppy there only after booting.
- **Several things at once.** Background programs and the system clock run while you use the prompt. An automatic test starts three programs and checks from the timestamps that they really overlapped.
- **Two consoles, or up to sixteen.** Each console has its own screen and prompt; Alt-F1 and Alt-F2 switch between the two shipped ones (`0A>`, `1A>`), Alt-F1 to Alt-F10 and Alt-1 to Alt-6 reach up to 16. Console 1 can work while console 0 is busy. The number is a system setting ([how](docs/sysgen.md#more-than-8-consoles), [how it works](docs/research/consoles.md)); 2, 8 and 16 are tested.
- **Writes persist.** Copying, deleting and renaming files on the hard disk survive a reboot, and the host checks the disk's directory and allocation afterwards.
- **Terminals.** Each console acts as a Heath H19 (which includes VT52) or as a VT100/ANSI terminal, chosen with `term` or a system setting, so full-screen programs can be set up for it ([codes and keys](docs/terminal.md)).
- **Status line.** The bottom row of every console shows `MP/M-86  Console n  User u  Printer p  Drive X:` for that console's command line, kept up to date by a resident process (`STATUS`). Programs get the other 24 rows. It is on by default; the `statusline` and `statusattr` system settings switch it off or change its colours ([settings](docs/sysgen.md)).
- **Zork I (ZIP).** Infocom's ZIP interpreter, built from the owner's CP/M-86 source with `tools/build_zip.py`, takes a story file on the command line (`zip zork1.z3`) and plays a user-supplied Zork I ([notes](docs/zork.md)).
- **WordStar.** A user-supplied copy of WordStar 3.30 for CP/M-86 can be installed for this terminal; creating, editing and saving a new file works, also on both consoles at once ([notes](docs/research/wordstar.md)). WordStar is not part of this project.
- **A C compiler.** A user-supplied Digital Research C 1.32 compiles, links and runs programs on the machine once patched with `tools/patch_apps.py` ([notes](docs/research/real-software.md)). The compiler is not part of this project.
- **Getting files on and off.** `python tools/cpmdisk.py` creates floppy images and lists, adds, extracts and deletes files on floppy and hard-disk images, with user areas. It also reads and writes the 320K disks of IBM PC CP/M-86, which much old software comes on ([how to use it](docs/disk-tool.md)). A manifest file can list the programs of a clean hard-disk image and the user area of each, so the image can be rebuilt with the same set every time ([image manifest](docs/image-manifest.md)).
- **Serial file transfer.** CP/M-86 Kermit for COM1 or COM2: you supply Columbia's portable sources, the project supplies the PC part and builds it. Files go both ways, and there is a terminal mode ([manual](docs/kermit.md)). Tested under 86Box, not on real hardware.
- **System generation.** The GENSYS questions (consoles, memory partitions, day file, ...) are asked on your PC, or read from a settings file, and checked before the system is built ([how](docs/sysgen.md)).
- **Printing.** MP/M's printer is the parallel port, which 86Box can write to a file on your PC. Consoles share it without mixing their output. The serial port can be added as a second printer ([how to set it up](docs/printing.md)).
- **Unattended tests.** The test machine types its own commands (so no keystrokes need to be sent from outside), and results are read back out of the disk image after the run. Two attended suites (`realkeys`, `realkeys16`, 86Box only) press real keys in the emulator's window instead, to test the keyboard path and Alt-F console switching; they need the window in front and the keyboard left alone for a few minutes (`docs/machines.md`).

## Limitations (please read)

- **Emulator only so far.** Everything is tested in [86Box](https://86box.net/) configured as an Amstrad PC1640. It has not been run on real hardware, on other emulators or on other machines. Machine profiles ([docs/machines.md](docs/machines.md)) give the Olivetti M24 its own build (`tools/build_m24.py`), images and manifest. Its floppy and hard-disk images boot and pass most tests on an emulated Olivetti M24 ([notes](docs/research/olivetti-m24.md); the XIOS reads its clock chip directly, which keeps the year modulo 8 only: see [machines.md](docs/machines.md)). The same images also boot and pass the tests on an emulated 286 AT (Award BIOS, EGA card, AT IDE disk; [notes](docs/research/at286.md)), including real keystrokes and 1.2 MB and 1.44 MB floppies, and on an emulated 386SX (25 MHz) and 386DX (40 MHz) with the same images and no changes ([notes](docs/research/386.md)). The PC1640 images also pass most suites on MAME, a second emulator written independently of 86Box ([notes](docs/research/mame.md)).
- **Consoles.** Two are generated unless you ask for more (the PC's serial ports are left free). More than 8 take memory for the screens of the extra consoles: the top of the 640K (36K for 16), so the last memory partitions are shorter. Up to 16 are supported and tested; more are not tried.
- **Floppy size.** The boot floppy is 360 KB, as the PC1640's BIOS requires for drive A. Larger floppy formats are not supported on this target yet.
- **24 lines.** With the status line on (the default) programs see a 24-line screen, not 25. Set `statusline = N` to get the 25th line back.
- **No graphics.** Text mode only, no colour graphics.
- **The serial port.** The operating system drives it only as an optional second printer, at a fixed 9600 baud. Serial file transfer is done by Kermit, which drives the port itself; under 86Box it needs 1200 baud ([why](docs/kermit.md#under-86box-use-1200-baud)).
- **Dates.** `TOD` sets and shows dates from 1978 to 2077 (two digits: 78 to 99 are 19xx, 00 to 77 are 20xx), leap days in 2000 and 2024 included ([audit](docs/research/year-2000.md)). At start-up the system takes the date and time from the PC's clock; `TOD` changes MP/M's copy only, not the PC's.
- **Known bugs and gaps.**
  - Some single-user CP/M-86 programs may not work with their files: dBASE II cannot use the databases it creates, because MP/M checks open files more strictly than CP/M did (ticket 26).
  - Under 86Box with a modern keyboard, on the PC1640 machine, after Num Lock has been turned on a separate cursor key types its number-pad digit (the AT and M24 machines do not). A fix would need our own keyboard interrupt code in front of the PC1640 BIOS, which cannot be done safely in 86Box; it stays a known limitation (issue #25, `docs/research/keyboard-drivers.md`).
  - A program that starts another program a second time can fail (error 0x20): MP/M refuses because the console now belongs to the first program (from the source; not tested).
  - GENSYS and MPMLDR on the disk only explain that the PC build does their work ([details](docs/utilities.md)).
  - The console keys (Alt-F1 and the others) are recognised only when typed on the keyboard, not when sent by other means.
  - The arrow keys, Home, End, Page Up, Page Down, Insert and Del send WordStar's commands, and only to programs that read the keyboard directly; at the command prompt they do nothing. The function keys do nothing.
- **The build needs software this repository cannot give you.** Intel's PL/M-86 compiler, the Amstrad BIOS ROMs and some disk images are not redistributable. You download them yourself (see "Building").
- **Licence position of the Digital Research parts is not fully settled** (see "Licences").
- **Built disk images are not published.** They contain Digital Research and other third-party binaries, so each user builds their own.

## Building and running

You need Windows (the scripts are developed there; of them only the disk image tool has been tried on Linux), Python 3, Docker, and [86Box](https://86box.net/). The Digital Research CP/M-86 tools run under the `emu2` emulator inside a small Docker image.

1. Download the Intel PL/M-86 compiler in a browser and save it under `vendor/`; `python tools/fetch.py --list` gives the page and the exact file name.
2. `python tools/rebuild.py` does the rest: downloads and checks the other third-party material into `vendor/` (git-ignored), builds the helper image, rebuilds MP/M-86, builds the floppy image (`build/pc1640/mpm86-pc1640.img`) and the hard-disk image (`build/pchd/mpm86-pchd.img`), tests both in 86Box and ends with `PASS` or `FAIL` (about 4 minutes).
   The two images are your disks: they hold all the utilities (and, on the hard disk, any applications you have installed), and building again keeps the files you saved on them.
3. To use an image yourself, start `86Box.exe -P build/86box -R vendor/86box-roms` (floppy) or with `-P build/86box-hd` (hard disk). Boot takes about a minute.

The individual steps and the remaining work are described in [`docs/NEXT.md`](docs/NEXT.md).

## Testing

- `python tools/rebuild.py --full` rebuilds everything and runs every suite below (about 20 minutes).
- `python tools/check.py` is the fast check (about 15 seconds, no emulator): the scripts parse, and the floppy and hard-disk images build. It runs automatically before each commit once you run `python tools/check.py --install`.
- `python tools/test86.py --build --suite concurrency` boots the floppy image in 86Box and checks that processes overlapped. Other suites: `consoles`, `utils` (every utility is run), `serial`, `parallel` and `noprinter` (printing), `sysgen` (changed system settings); with `--hd`: `hdboot`, `hdfull`, `hdpersist` (boots twice and checks the changes survive).
- The PC1640 images can also be run in MAME (`--emulator mame`, you supply MAME and its ROM sets; the M24 floppy images run there too, for information only: [notes](docs/research/mame.md)). The floppy and hard-disk suites, the serial timing test and the Kermit transfer pass there, about six times faster than the clock (the timing test runs at real speed); the differences from 86Box (a clock that starts at 1980 until the harness sets it, a printer port that is always busy) are recorded in the notes.
- The Olivetti M24 images can also be run in a second emulator, PCE (`--emulator pce`, you supply PCE: [notes](docs/research/pce-m24.md)). Most suites pass there; the differences from 86Box are recorded in the notes.

## Where to look

| What | Where |
|---|---|
| Handoff: how to rebuild, current state, gotchas | [`docs/NEXT.md`](docs/NEXT.md) |
| Work list | Gitea issues (the first 39 are archived in [`docs/tickets-archive/`](docs/tickets-archive/)) |
| Where this differs from DRI's MP/M-86 2.0 | [`docs/divergences.md`](docs/divergences.md) |
| Research notes (how the boot works, consoles, utilities, toolchain, floppy formats) | [`docs/research/`](docs/research/) |
| Decisions | [`docs/adr/`](docs/adr/) and [`CLAUDE.md`](CLAUDE.md) |
| Project terms | [`GLOSSARY.md`](GLOSSARY.md) |
| Our hardware layer, loader and boot sector | `xios/` |
| Our test programs | `tests/` |
| Build scripts and test tools | `tools/` |

## Licences

The original work in this repository (build scripts, tests, documents, the boot sector and the PC1640-specific parts) is under the [MIT Licence](LICENSE).

The MIT Licence does **not** cover Digital Research material or the other third-party material this project builds on or downloads: `xios/XIOS.A86` and `xios/LDBIOS.A86` are derived from Digital Research example code and keep Digital Research's copyright and permission notice, and the Digital Research source and binaries, the Intel tools and the PC ROMs are downloaded, never stored here. [`NOTICE.md`](NOTICE.md) lists each case and the terms. The research behind it, including what is not yet settled, is in [`docs/research/licences.md`](docs/research/licences.md). This is not legal advice.
