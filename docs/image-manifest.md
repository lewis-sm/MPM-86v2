# Image manifest: the default contents of the hard-disk image

A manifest is a JSON file that lists what goes into a disk image and in which user area, so that a clean image can be rebuilt with the same set of programs every time. Each machine has its own default, named in its profile ([machines.md](machines.md)): `images/pc1640hd-default.json`, `images/m24hd-default.json` (Olivetti M24) and `images/at286hd-default.json` (the 286 AT). They start as copies; edit the one for your machine. The file lists names and paths only. The programs themselves are other people's and are not in the repository.

```
python tools/build.py --machine at286 --hd --freshbuild                      the machine's own manifest
python tools/build.py --hd --freshbuild images/pc1640hd-default.json         another manifest, by name
```

`--machine` defaults to the PC1640. `tools/build_m24.py` is `build.py --machine m24`.

`--freshbuild` writes a **new** disk: a new boot sector and partition table, MPMLDR, `MPM.SYS` and the files the manifest lists, and nothing else. Your old image is kept as `build/pchd/mpm86-pchd.img`'s `.previous.img` copy (the same safety copy as `--fresh`). It does not add installed applications from `build/apps` by itself, and it does not carry your files over. It does not go with `--test`, `--add` or `--gensys`. `--hd` must match the manifest's `"image"`. System settings still come from `sysgen-hd.ini` (docs/sysgen.md).

A build always starts from a blank disk and then writes the files, so there is no step that deletes the old files: what is not in the manifest is not on the disk.

## Format

```json
{
  "image": "hd",
  "contents": [
    {"user": 0, "name": "MP/M-86 2.0 and its utilities",
     "source": {"type": "build", "what": "system"}},
    {"user": 3, "name": "SuperCalc 2",
     "source": {"type": "folder", "path": "build/apps/sc2"}},
    {"user": 5, "name": "Tools from a floppy",
     "source": {"type": "image", "path": "floppy_images/tools.img", "user": 0},
     "files": ["*.CMD"], "shared": ["*.CMD"]}
  ]
}
```

- `"image"`: `"hd"` or `"floppy"`.
- `"contents"`: the entries, in order. Several entries may use the same user area (WordStar and dBASE both go to user 0), but a file name may appear once in an area.
- Each entry has `"user"` (0 to 15), `"name"` (what it is; shown nowhere else) and a `"source"`. `"note"` is free text.

| Source | Meaning |
| --- | --- |
| `{"type": "build", "what": "system"}` | `MPM.SYS`, MPMLDR's boot files and every utility and test program this build makes. Exactly one entry has it, in user area 0. |
| `{"type": "folder", "path": "..."}` | The files in a folder on the host. A file `.shared` in the folder lists (one name a line) the files that are read-only and system. |
| `{"type": "image", "path": "...", "user": N}` | The files of user area N (default 0) of a disk image of any format `tools/cpmdisk.py` reads: a floppy image, a 320K CP/M-86 disk, or another hard-disk image. Its read-only and system files stay so. |

Optional on every entry:

- `"files"`: CP/M-style patterns (`*.CMD`, `WS*.*`) that choose files from the source. The default is all of them. A pattern that matches nothing is an error.
- `"shared"`: patterns of the files that get the read-only and system attributes (docs/disk-tool.md, Shared files). It overrides the source's own record. `[]` shares nothing.

Paths are relative to the project folder, or absolute. A manifest with a mistake is refused before anything is built, and the message lists every mistake.

Only the read-only plus system pair is recorded. A file with only one of the two attributes (WINSTALL.CMD, system only) comes out with neither.

## The build without a manifest

A plain `--hd` build copies every folder in `build/apps` into user area 0, except folders marked `.manifest-only`. A folder holding a file whose name is not a CP/M 8.3 name stops it. `--no-apps` leaves them all out; the repository's checks build that way. With `--freshbuild` only the folders the manifest names are read.

## Where the files come from

- **Programs built here**: the `build` source. This is the old "user 0".
- **Installed applications**: `build/apps/<name>`, made by `tools/install_*.py` from the originals.
- **A disk you hold**: the `image` source, for example a floppy image dropped into `floppy_images`.
- **Your current hard disk**: `tools/export_userareas.py` copies its user areas out into `build/apps` folders:

```
python tools/export_userareas.py build/pchd/mpm86-pchd.img --user 3 --name 3=sc2
python tools/export_userareas.py build/pchd/mpm86-pchd.img --user 0 --name 0=user00-extras --skip "*.CMD" --skip MPM.SYS
```

`export_userareas.py IMAGE` options:

- `--to DIR`: where the folders go (default `build/apps`, which git ignores).
- `--user N`: only this user area; repeat it for several. The default is every area that holds files.
- `--name N=NAME`: the folder name for area N (default `userNN`; use the program's name once you know it).
- `--skip PATTERN`: leave out matching files, in every area exported (repeatable).
- `--force`: write into a folder that already has files.

Each folder gets a `.shared` file (the image's read-only and system files) and a `.manifest-only` marker. The marker stops the ordinary `--hd` build putting that folder into user area 0 as it does for installed applications: only a manifest says where it goes.

## The default manifest

`images/pc1640hd-default.json` is the default for the PC1640 hard disk. In user 0: MP/M-86 and the BASIC programs. Then WordStar in user 1, dBASE in 2, SuperCalc in 3, Rogue in 9 (run `ROGUEM`) and Turbo Pascal in 10. To change where something lives, change its `"user"` and build again. A program in an area other than 0 is run from that area (`user 3`).

Some programs need a patched copy to run under MP/M-86 (`SC2M.CMD`, `ROGUEM.CMD`, `TURBOM.CMD`, the Digital Research C folder `drc_mpm`): `python tools/patch_apps.py` writes them into the `build/apps` folders, where the next `--freshbuild` picks them up (docs/research/real-software.md).
