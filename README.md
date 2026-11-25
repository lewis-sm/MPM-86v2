# MP/M-86 rebuild for the Amstrad PC1640

A reproducible rebuild of **MP/M-86 2.0**, Digital Research's 1981 multi-user, multitasking operating system for the Intel 8086, from its original source code, with a new hardware layer written for the **Amstrad PC1640** (an 8086 IBM-PC compatible from 1987). The result boots from a floppy-disk image and from a hard-disk image under the 86Box emulator, shows the MP/M-86 prompt, and runs several programs at the same time on two consoles.

This is a hobby/preservation project. It is not affiliated with Digital Research, DRDOS Inc., Amstrad or Intel.

## What MP/M-86 is

CP/M-86 was a single-user operating system. MP/M-86 added real multitasking and multiple terminals: several programs run at once, each user (or console) has a prompt of its own, and background programs keep running while you work. In this build the machine has two consoles on the one PC screen. You switch between them with **Alt-F1** and **Alt-F2**, and each keeps its own screen and its own prompt (`0A>` and `1A>`).

## What works today

- **Rebuild from source.** The kernel modules, the loader, the resident system processes and 22 command-line utilities (DIR, TYPE, PIP, ERA, REN, ED, STAT, ...) are assembled and compiled from the Digital Research source with the period tools (Digital Research's ASM86 and GENCMD, Intel's PL/M-86). The stock modules are rebuilt byte for byte against Digital Research's shipped binaries where the original files exist.
- **A new XIOS for the PC1640.** MP/M-86 asks the machine-specific layer (the XIOS) to do all hardware work. Ours drives disks through the PC BIOS, runs the system tick at 50 Hz, writes straight to the video memory for fast screens, and takes keyboard input through the BIOS.
- **Two boot media.**
  - A 360 KB floppy-disk image (drive A: and B:).
  - A 20 MB hard-disk image (615 cylinders, 4 heads, 17 sectors), with a boot sector, a partition table entry and a CP/M-86 file system. On the hard disk image A: is the hard disk and B: the floppy drive.
- **Several things at once.** Background programs and the system clock run while you use the prompt. An automatic test starts three programs and checks from the timestamps that they really overlapped.
- **Two consoles.** Each has its own screen page and prompt, with Alt-F1/Alt-F2 to switch. Console 1 can work while console 0 is busy.
- **Writes persist.** Copying, deleting and renaming files on the hard disk survive a reboot, and the host checks the disk's directory and allocation afterwards.
- **Unattended tests.** The test machine types its own commands (so no keystrokes need to be sent from outside), and results are read back out of the disk image after the run.

## Limitations (please read)

- **Emulator only so far.** Everything is tested in [86Box](https://86box.net/) configured as an Amstrad PC1640. It has not been run on real hardware, on other emulators or on other machines. Testing on other machines (Olivetti M24, 286, 386) and under MAME is planned, not done.
- **Only two consoles.** More are not yet supported or tested.
- **Floppy size.** The boot floppy is 360 KB, as the PC1640's BIOS requires for drive A. Larger floppy formats are not supported on this target yet.
- **No printing or serial support, no graphics.** Text mode only. There is no printer output, no serial file transfer, no colour graphics.
- **Dates.** The system has not been checked for Year 2000 and later dates.
- **Known bugs and gaps.**
  - A program that starts another program a second time can fail (error 0x20), not yet investigated.
  - The MP/M GENCMD utility cannot read the Intel hex files that this build's toolchain produces, so it is only tested for running.
  - The Alt-F1/Alt-F2 keys are recognised only when typed on the keyboard, not when sent by other means.
- **The build needs software this repository cannot give you.** Intel's PL/M-86 compiler, the Amstrad BIOS ROMs and some disk images are not redistributable. You download them yourself (see "Building").
- **Licence position of the Digital Research parts is not fully settled** (see "Licences").
- **Built disk images are not published.** They contain Digital Research and other third-party binaries, so each user builds their own.

## Building and running

You need Windows (the scripts are developed there; Linux has not been tried), Python 3, Docker, and [86Box](https://86box.net/). The Digital Research CP/M-86 tools run under the `emu2` emulator inside a small Docker image.

1. `docker build -t mpm86-cpm86host tools/docker` builds the helper image.
2. `python tools/fetch.py` downloads and checks the third-party material into `vendor/` (git-ignored). Some items need a browser download or your own copy; `python tools/fetch.py --list` shows what is missing and where to get it.
3. `python tools/build_stock.py`, then `python tools/build_utils.py`, then `python tools/build_pc1640.py` for the floppy image (`build/pc1640/mpm86-pc1640.img`), or `python tools/build_pc1640.py --hd` for the hard-disk image (`build/pchd/mpm86-pchd.img`).
4. Start 86Box with the configuration in `build/86box` (the test scripts write one for you). Boot takes about a minute.

Everything about building, testing and the remaining work is also in [`docs/NEXT.md`](docs/NEXT.md). A single command that does the whole thing from a clean checkout is planned (ticket 08).

## Testing

- `python tools/check.py` is the fast check (about 15 seconds, no emulator): the scripts parse, and the floppy and hard-disk images build. It runs automatically before each commit once you run `python tools/check.py --install`.
- `python tools/test86.py --build --suite concurrency` boots the floppy image in 86Box and checks that processes overlapped. Other suites: `consoles`, `utils` (every utility is run); with `--hd`: `hdboot`, `hdfull`, `hdpersist` (boots twice and checks the changes survive).

## Where to look

| What | Where |
|---|---|
| Handoff: how to rebuild, current state, gotchas | [`docs/NEXT.md`](docs/NEXT.md) |
| Work list (one ticket per file) | [`.scratch/mpm86-rebuild/issues/`](.scratch/mpm86-rebuild/issues/) |
| Research notes (how the boot works, consoles, utilities, toolchain, floppy formats) | [`docs/research/`](docs/research/) |
| Decisions | [`docs/adr/`](docs/adr/) and [`CLAUDE.md`](CLAUDE.md) |
| Project terms | [`GLOSSARY.md`](GLOSSARY.md) |
| Our hardware layer, loader and boot sector | `xios/` |
| Our test programs | `tests/` |
| Build scripts and test tools | `tools/` |

## Licences

The original work in this repository (build scripts, tests, documents, the boot sector and the PC1640-specific parts) is under the [MIT Licence](LICENSE).

The MIT Licence does **not** cover Digital Research material or the other third-party material this project builds on or downloads: `xios/XIOS.A86` and `xios/LDBIOS.A86` are derived from Digital Research example code and keep Digital Research's copyright and permission notice, and the Digital Research source and binaries, the Intel tools and the PC ROMs are downloaded, never stored here. [`NOTICE.md`](NOTICE.md) lists each case and the terms. The research behind it, including what is not yet settled, is in [`docs/research/licences.md`](docs/research/licences.md). This is not legal advice.
