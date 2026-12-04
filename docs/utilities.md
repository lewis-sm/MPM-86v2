# MP/M-86 commands on the disk images

Every command in the MP/M-86 User's Guide's summary table is available on both the floppy and the hard-disk image, either as DRI's program built from the 2.0 source, as a command built into the system, or, for two of them, as a short program that tells you what to do instead. The guide gives the syntax of each.

## Commands

| Command | What it does | Source |
|---|---|---|
| `ABORT` | Stops a running program | disk 07 |
| `ASM86` | 8086 assembler | disks 10 and 11 |
| `ATTACH` | Gives a detached program its console back | disk 07 |
| `CONSOLE` | Shows the console number | disk 07 |
| `DDT86` | Debugger | disk 06 |
| `DIR` | Directory | disk 07 |
| `DSKRESET` | Resets drives | disk 07 |
| `ED` | Text editor | disk 08 |
| `ERA`, `ERAQ` | Erase files (`ERAQ` asks first) | disk 07 |
| `GENCMD` | Makes a `.CMD` program from ASM86's `.H86` file | disk 08 |
| `GENDEF` | Makes disk definition tables | disk 08 |
| `GENSYS` | **Points to the PC build** (below) | ours, `shims/NOGENSYS.A86` |
| `MPMLDR` | **Points to the PC build** (below) | ours, `shims/NOMPMLDR.A86` |
| `MPMSTAT` | System status | disk 09 |
| `PIP` | Copies files | disk 08 |
| `PRINTER` | Shows or sets this console's printer | built in |
| `REN` | Renames files | disk 07 |
| `SDIR` | Directory with options | disk 09 |
| `SET` | File and disk attributes, passwords, time stamps | disk 07 |
| `SHOW` | Disk status | disk 07 |
| `SPOOL` | Prints files in the background | disk 07 |
| `STAT` | File and disk statistics | disk 08 |
| `STOPSPLR` | Stops the spooler | disk 07 (`SSPOOL.PLM`) |
| `SUBMIT` | Runs the commands in a `.SUB` file | disk 05 |
| `TERM` | Chooses this console's terminal: `term vt100` or `term h19` ([terminals](terminal.md)) | ours, `xios/TERM.A86` |
| `TOD` | Time and date | disk 07 |
| `TYPE` | Shows a text file | disk 07 |
| `USER` | Shows or sets the user number | built in |

The images also carry three test programs of ours: `CTEST`, `SCR` and `LPTEST`. (A fourth, `VTTEST`, is only on test images.)

## GENSYS and MPMLDR

Both prepare the system before it runs. Here the PC that builds the disk image does that work, so the two commands only print where to go.

| On a 1981 system | Here |
|---|---|
| `GENSYS` asks for the system's settings and writes `MPM.SYS`. | `python tools/build_pc1640.py --hd --gensys` (floppy: without `--hd`) asks the same questions, writes `MPM.SYS` and puts it on the disk ([system generation](sysgen.md)). There is no 2.0 GENSYS source to build. |
| `MPMLDR`, the loader, is run from CP/M-86 or copied to the boot tracks. | The same build assembles the loader with our disk driver and puts it on the reserved tracks, behind our boot sector. The machine starts it at power-on. |

To change a setting, see [system generation](sysgen.md).

## Writing a program on the machine

```
ed hello.a86
asm86 hello
gencmd hello 8080
hello
```

`GENCMD` reads the `.H86` files that `ASM86` writes, and plain Intel hex files. Leave off `8080` for a program with separate code and data segments. Do not type while `ASM86` or `SUBMIT` is working: a waiting key stops them.

## How they are built

Two of DRI's sources are changed: `PIP`, so that a wildcard copy keeps the first 16K of larger files, and `PIP` and `GENCMD`, to work with the compiler used here. Each change is listed in [divergences](divergences.md); the downloaded source is not edited.

`python tools/build_utils.py` builds the programs of disks 06 to 11 (see [the research notes](research/utilities-rebuild.md)), `python tools/build_stock.py` builds `SUBMIT`, and `tools/build_pc1640.py` assembles the two pointer programs and puts everything on the images. `python tools/test86.py --build --suite utils` runs the commands in 86Box.
