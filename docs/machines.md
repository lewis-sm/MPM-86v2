# Machine profiles

The build targets more than one machine. A **machine profile** (`tools/machines.py`) holds what differs between them, so each machine has its own build folders, images, settings files and manifest, and the PC1640 stays the default.

| | `pc1640` (default) | `m24` |
|---|---|---|
| Machine | Amstrad PC1640 | Olivetti M24 (notes: [research/olivetti-m24.md](research/olivetti-m24.md)) |
| Build script | `tools/build_pc1640.py` | `tools/build_m24.py` (same as `build_pc1640.py --machine m24`) |
| Floppy image | `build/pc1640/mpm86-pc1640.img` | `build/m24/mpm86-m24.img` |
| Hard-disk image | `build/pchd/mpm86-pchd.img` | `build/m24hd/mpm86-m24hd.img` |
| System settings ([sysgen.md](sysgen.md)) | `sysgen-floppy.ini`, `sysgen-hd.ini` | `sysgen-m24-floppy.ini`, `sysgen-m24-hd.ini` |
| Default manifest ([image-manifest.md](image-manifest.md)) | `images/pc1640hd-default.json` | `images/m24hd-default.json` |
| Hard-disk heads the build starts from | 4 | 5 (the XIOS and loader also ask the BIOS) |
| 86Box machine, CPU clock | `pc1640`, 7.16 MHz | `m24`, 8 MHz |

```
python tools/build_m24.py                                       floppy
python tools/build_m24.py --hd --freshbuild images/m24hd-default.json
python tools/test86.py --machine m24 [--hd] --suite NAME --build
```

To start an image by hand in 86Box, use the config `rebuild.py` writes (an existing one is left alone; delete it to have it rewritten):

| | floppy | hard disk |
|---|---|---|
| PC1640 | `86Box.exe -P build/86box -R vendor/86box-roms` | `... -P build/86box-hd ...` |
| M24 | `... -P build/86box-m24 ...` | `... -P build/86box-m24-hd ...` |

`test86.py --machine NAME` builds with that machine's profile and runs it on that 86Box machine. The two manifests start as copies; edit each for its machine. Each machine keeps its own settings files and user files, so a build for one never touches the other's disk.

## Adding a machine
Add an entry to `PROFILES` in `tools/machines.py` (folders and tags, settings and manifest files, head count, 86Box machine, clock and hard-disk controller) and, if you want a short command, a script like `tools/build_m24.py`. Differences the build cannot know in advance (the BIOS's head count, for one) are found by the XIOS at run time, which is why the XIOS source has no per-machine switches yet.
