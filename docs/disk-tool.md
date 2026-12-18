# `cpmdisk.py` user guide

`tools/cpmdisk.py` works on MP/M-86 and IBM PC CP/M-86 disk images from your PC: it creates floppy images, and lists, adds, extracts and deletes files on floppy and hard-disk images. It needs only Python 3, on Windows or Linux.

- [Quick start](#quick-start)
- [Before you start](#before-you-start)
- [Commands](#commands): [new](#new), [list](#list), [put](#put), [get](#get), [rm](#rm), [check](#check)
- [Names and patterns](#names-and-patterns)
- [User areas](#user-areas)
- [Shared files](#shared-files)
- [CP/M-86 320K disks](#cpm-86-320k-disks)
- [Using an image in 86Box](#using-an-image-in-86box)
- [Disk formats](#disk-formats)
- [Messages and what to do](#messages-and-what-to-do)
- [What it does not do](#what-it-does-not-do)

## Quick start

Run the commands from the project folder.

```
python tools/cpmdisk.py new mydisk.img
python tools/cpmdisk.py put mydisk.img report.txt
python tools/cpmdisk.py list mydisk.img
python tools/cpmdisk.py get mydisk.img REPORT.TXT --to saved --text
```

This makes a blank 360K floppy, copies `report.txt` onto it, shows what is there, and copies the file back into the folder `saved`.

The hard disk takes the same commands:

```
python tools/cpmdisk.py list build/pchd/mpm86-pchd.img
```

## Before you start

- **Close 86Box** before you change an image it is using. MP/M keeps its own record of the free space on a disk, and changing the disk underneath it can damage files.
- **Keep a copy** of an image that matters. `put --replace` and `rm` cannot be undone.
- A command that changes an image (`put`, `rm`) does all of its work or none of it. `get` checks every file before it writes any.

## Commands

The form is `python tools/cpmdisk.py <command> <image> ...`. Add `--help` after a command for its option list. The tool recognises the format of an existing image from its size, so only `new` asks for one.

### new

Makes a blank, formatted data disk.

```
python tools/cpmdisk.py new IMAGE [--format 320|360|720|1200|1440|hd]
```

| Option | Meaning |
|---|---|
| `--format 360` | 360K floppy (the default). Use this for the PC1640. |
| `--format 320` | 320K floppy for IBM PC CP/M-86. **MP/M on this project cannot read it** ([320K disks](#cpm-86-320k-disks)). |
| `--format 720` | 720K floppy. MP/M reads it as drive B: of an image built with `--drive-b 720` (PC1640 and M24), and an M24 or 286 AT image built with `--drive-a 720` boots from it (see [machines.md](machines.md)); the standard images do not. |
| `--format 1200` | 1.2 MB floppy (5.25 inch high density). MP/M reads it as drive A: or B: of an image built with `--drive-a 1200` or `--drive-b 1200` (286 AT; [machines.md](machines.md)). |
| `--format 1440` | 1.44 MB floppy (3.5 inch high density). The same with `1440`. |
| `--format hd` | 20 MB hard-disk volume. |

`new` never overwrites an existing file. A new image does not boot; `tools/build.py` makes the bootable ones.

### list

Shows the files and the free space.

```
python tools/cpmdisk.py list IMAGE [--user N]
```

```
 0  WS.CMD           21760  RS-
 0  WSMSGS.OVR       29056  RS-
 2  GUIDE.TXT         2816  ---
3 files; 360K floppy (40 x 2 x 9): 292K free, 61 directory entries free
directory entries in use (one per 32K of a file; the disk's 64 are shared by all user areas):
  user 0          2 of 64
  user 2          1 of 64
  total           3 of 64  (61 free)
```

The last lines count the directory entries in use in each user area, and in all, against the disk's maximum (the directory is one table, so the maximum is the same for every area: 64 on a 360K floppy, 256 on a 720K one, 512 on the hard disk). A file takes one entry for every 32K (16K on a 720K floppy), so a large file uses several. `other` counts entries that are not files (a disk label or date stamps), when there are any. The counts cover the whole disk even with `--user`.

The columns are the user area, the name, the size in bytes and the attributes: `R` read-only, `S` system, `A` archive. Without `--user`, every user area is listed. System files are listed too (MP/M's `DIR` hides them).

### put

Copies files from your PC onto the image.

```
python tools/cpmdisk.py put IMAGE FILE|FOLDER... [--user N] [--shared] [--replace] [--as NAME.EXT]
```

| Option | Meaning |
|---|---|
| `--user N` | Put the files in user area N (default 0). |
| `--replace` | Overwrite a file of the same name in that user area, even a read-only one. Its old attributes are dropped: add `--shared` again for a shared file. |
| `--shared` | Mark the files read-only and system (see [Shared files](#shared-files)). |
| `--as NAME.EXT` | The name to give the file on the disk. For one file only. |

Examples:

```
python tools/cpmdisk.py put mydisk.img a.txt b.cmd
python tools/cpmdisk.py put mydisk.img *.txt --user 3
python tools/cpmdisk.py put mydisk.img "My long letter.txt" --as LETTER.TXT
python tools/cpmdisk.py put mydisk.img build/apps/wordstar
python tools/cpmdisk.py put mydisk.img report.txt --replace
```

- **Folders:** every file directly in the folder is copied. Subfolders and files whose names start with a dot are left out. If the folder has a file called `.shared`, the files it names are marked shared (`tools/install_wordstar.py` and `install_dbase.py` write one).
- **Wildcards** such as `*.txt` work in PowerShell, the Command Prompt and Linux shells.
- **Names** are stored in capitals.
- **Size:** MP/M files are made of 128-byte records. The last record is filled with ^Z (byte 1A), which marks the end of a text file.

### get

Copies files from the image to your PC.

```
python tools/cpmdisk.py get IMAGE [PATTERN...] [--user N] [--to FOLDER] [--text] [--force]
```

| Option | Meaning |
|---|---|
| `--user N` | Take the files from user area N (default 0). One area per command. |
| `--to FOLDER` | Where to write them (default: the current folder). The folder is created if needed. |
| `--text` | Cut each file at the first ^Z. For text files only: it shortens a program or data file. |
| `--force` | Overwrite files that already exist on your PC. |

Without a pattern, `get` copies every file in the user area. If one of several patterns matches nothing, nothing is copied.

```
python tools/cpmdisk.py get mydisk.img --to everything
python tools/cpmdisk.py get mydisk.img "*.TXT" "*.DOC" --to saved --text
```

Without `--text`, a file comes back with its size rounded up to a multiple of 128 bytes. A character in a name that your PC does not allow is written as `_`.

### rm

Deletes files from the image.

```
python tools/cpmdisk.py rm IMAGE PATTERN... [--user N]
```

```
python tools/cpmdisk.py rm mydisk.img LETTER.TXT
python tools/cpmdisk.py rm mydisk.img "*.BAK" --user 1
```

There is no confirmation question, and read-only files are deleted too. If one of the patterns matches nothing, nothing is deleted. A deleted file's password entry is removed with it.

### check

Checks that no two files use the same space and that no file points outside the disk.

```
python tools/cpmdisk.py check IMAGE
```

It prints `directory consistent`, or one `DAMAGED:` line for each problem and exits with an error. It does not check the contents of files and repairs nothing.

## Names and patterns

A name is 1 to 8 characters, then optionally a dot and up to 3 more. Letters, digits and signs such as `$ - _` are accepted. A space and `< > . , ; : = ? * [ ] % | ( ) / \ "` are not.

`get` and `rm` take patterns, matched against the name and the type separately. `*` stands for any run of characters and `?` for exactly one.

| Pattern | Matches |
|---|---|
| `*` or `*.*` | every file |
| `*.TXT` | every file of type TXT |
| `WS*.*` | every file whose name starts with WS |
| `WS*` | files whose name starts with WS **and have no type** |
| `LIST?.COM` | `LIST1.COM`, but not `LIST.COM` |

Put quotes round a pattern in a Linux shell, so the shell does not expand it. Capitals do not matter.

## User areas

A disk has 16 user areas, 0 to 15. Files of the same name can exist in several of them.

- `list` shows all areas; `list --user 3` shows one.
- `put`, `get` and `rm` work on one area per command, chosen with `--user` (default 0).
- To move a file to another area, `get` it, `put` it with the new `--user`, then `rm` the old one.
- To copy whole areas out of an image into folders, use `tools/export_userareas.py`; to rebuild a clean hard disk with chosen programs in chosen areas, use an image manifest and `build.py --hd --freshbuild FILE`. Both are in [image-manifest.md](image-manifest.md).

```
python tools/cpmdisk.py get mydisk.img PLAN.TXT --to moving
python tools/cpmdisk.py put mydisk.img moving/PLAN.TXT --user 1
python tools/cpmdisk.py rm mydisk.img PLAN.TXT
```

Inside MP/M, **each console starts in the user area with its own number**: the second console's prompt is `1C>` (or `1A>` on a floppy system) and does not see your files in user 0. Type `user 0` there, put the files in user 1, or share them.

## Shared files

`--shared` marks a file read-only and system. In **user area 0**, MP/M then finds it from every user area and lets several programs open it at the same time. Program files such as WordStar's need this to run on both consoles. `tools/build.py` marks every `.CMD` program it puts in user area 0 this way (the utilities, `SUBMIT`, `TERM`, ...), so they run from any user area; `DIR` then does not list them, `SDIR` does. To change or erase one inside MP/M, clear the attribute first (`SET name.CMD [RW,DIR]`).

- The file cannot be changed or erased inside MP/M while it is marked.
- `DIR` does not show it; `list` does.
- Do not share files that a program writes to.

## CP/M-86 320K disks

Much CP/M-86 software comes on 320K disk images in the format of IBM PC CP/M-86: 40 cylinders, two sides, 8 sectors a track. In 86Box, MP/M gets read errors from such a disk: it expects 9 sectors a track. Copy the files to a 360K floppy or to the hard disk on your PC instead.

Every command works on these images; the tool knows them by their size (327,680 bytes). To move the files of `ports1.img` to a floppy MP/M can read:

```
python tools/cpmdisk.py list ports1.img
python tools/cpmdisk.py get ports1.img --to ports1
python tools/cpmdisk.py new ports1-360.img
python tools/cpmdisk.py put ports1-360.img ports1
```

Or put the folder straight onto the hard disk: `python tools/cpmdisk.py put build/pchd/mpm86-pchd.img ports1`.

- `get` takes one user area at a time. `list` shows whether there is more than area 0.
- File attributes are not kept: add `--shared` to `put` for files that need it.
- A file copied this way is not necessarily one MP/M can run: it must be a CP/M-86 `.CMD` program, and some single-user programs do not work under MP/M.

## Using an image in 86Box

- Choose the image in 86Box as the floppy for drive A: or B:. The second drive has to be set up in the machine's configuration.
- On the hard-disk system the floppies are A: and B: and the hard disk is C:. The PC tries drive A: first when it starts, so **put a data floppy there only after it has booted**.
- After swapping a floppy while MP/M is running, type `dskreset` before you write to it.
- `dir b:` lists the floppy; `pip c:=b:*.*` copies its files to the hard disk (`pip c:=b:*.*[g1]` takes them from user area 1). An image built before 2026-12-04 has a PIP that cuts the first 16K off larger files in such a copy: build it again first ([divergences](divergences.md), D1).

Files you add to your own hard-disk image (`build/pchd/mpm86-pchd.img`) are kept when it is built again (`docs/NEXT.md`, "Your disks").

`tools/build_distdisks.py` makes ready-filled 360K and 320K floppies with the files of the MP/M-86 distribution disks: [distribution disks](distribution-disks.md).

## Disk formats

| `--format` | Image size (bytes) | Cylinders x heads x sectors | Reserved tracks | Block | Room for files | Directory entries | One entry covers | MP/M definition |
|---|---|---|---|---|---|---|---|---|
| `320` | 327,680 | 40 x 2 x 8, [side 1 backwards](#track-order-of-the-320k-format) | 1 | 2K | 316K | 64 | 32K | none |
| `360` | 368,640 | 40 x 2 x 9 | 2 | 2K | 348K | 64 | 32K | `xios/PC360.DEF` |
| `720` | 737,280 | 80 x 2 x 9 | 2 | 2K | 702K | 256 | 16K | drive A: or B: of a `--drive-a 720` or `--drive-b 720` build: `xios/PC360.DEF` with that drive's line replaced by one made from this format (`floppy_def` in `tools/build.py`) |
| `1200` | 1,228,800 | 80 x 2 x 15 | 2 | 4K | 1,176K | 256 | 32K | the same, with `1200` |
| `1440` | 1,474,560 | 80 x 2 x 18 | 2 | 4K | 1,412K | 256 | 32K | the same, with `1440` |
| `hd` | 21,411,840 | 615 x 4 x 17 | 4 | 4K | 20,784K | 512 | 32K | `xios/PCHD.DEF` |

A file takes whole blocks and at least one directory entry (a bigger file takes more), so a disk can run out of entries before it runs out of space. All formats use 512-byte sectors and no skew. A CP/M "track" is one head of one cylinder. An image file holds the tracks in the order cylinder 0 head 0, cylinder 0 head 1, cylinder 1 head 0, and so on.

### Track order of the 320K format

`360`, `720` and `hd` number their tracks in the order of the image file. `320` does not: it fills head 0 from cylinder 0 to 39, then head 1 from cylinder 39 back to 0. Byte 511 of the disk is 1, which marks it as double sided.

`tools/diskdefs` describes the `360`, `720` and `hd` formats for [cpmtools](http://www.moria.de/~michael/cpmtools/), if you prefer it.

## Messages and what to do

A command that stops with an error exits with status 1, or 2 for a mistyped command or option.

| Message | What to do |
|---|---|
| `... is not a CP/M file name` | Give the file an 8.3 name with `--as`, or rename it. |
| `N:NAME is already on the disk` | Add `--replace`, or use another name or user area. |
| `two of the files are called NAME on the disk` | Two files you named would get the same name. Put them one at a time. |
| `--as names one file; N were given` | Use `--as` with a single file. |
| `disk full: ...` | Delete files, or use another disk. Nothing was added. |
| `directory full adding NAME` | The disk has no directory entries left. Delete files or use another disk. |
| `no such file: ...` | Check the path of the file on your PC. |
| `nothing in user area N matches ...` | Run `list` to see the names and their user areas. |
| `NAME is not on the disk` | As above. |
| `... already exists` | `new`: choose another file name. `get`: add `--force` or another `--to` folder. |
| `two files on the disk would both be written to ...` | Their names differ only in characters your PC does not allow. Get them one at a time into different folders. |
| `N bytes is not the size of a known format` | The file is not a 320K, 360K or 720K floppy image or a hard-disk image of this project. |
| `cannot read ...` | Check the image's path. |
| `cannot replace ...: close 86Box ...` | Close 86Box, or whatever else has the image open. |
| `the directory is damaged, nothing was changed` | Copy off what you can with `get`, then use a fresh image. |

## Other disk images

`cpmdisk.py` reads the formats listed above. Two other tools only copy files out:

- `python tools/victor_extract.py IMAGE OUTDIR`: a Victor 9000 (Sirius 1) CP/M-86 single-sided disk, as a plain sector image of 626688 bytes. Files of user area 0 go to `OUTDIR`, others to `OUTDIR/uN`; files already there are overwritten. The layout was worked out from a few disks.
- `python tools/imd_extract.py DISK.IMD OUTDIR`: an ImageDisk file (they start with the text `IMD`); the defaults suit the CompuPro MP/M-86 disks.

## What it does not do

MS-DOS (FAT12) disks, 1.44 MB disks, making a disk bootable, creating passwords or date stamps, changing the attributes of a file already on a disk (use `put --replace`), and repairing damaged disks.
