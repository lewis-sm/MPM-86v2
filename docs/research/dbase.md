# dBASE II 2.41 for CP/M-86 on MP/M-86 (ticket 20), 2026-11-27

**State: installs and starts, but cannot use a database on the unmodified kernel.** With the BDOS file-control-block checksum switched off (a temporary experiment, not kept) it creates, fills, lists and indexes one.

Known issue, deferred by the owner on 2026-11-27: ticket 26.

## The copy used
User-supplied, `vendor/apps/dbaseii/dbase86.zip` (git-ignored), SHA-256 `741b06bc07cdeb00289118d1cc19ca1b67f54ba508d2624bc54b36e1ccfbcc27`; banner "dBASE II/86 Ver 2.41 1 February 1984". Proprietary Ashton-Tate software, never committed or published. An earlier download (`dbaseii.img`) was the CP/M-80 release (`.COM` programs, 8080 code) and cannot run.

## Install and test
- `python tools/install_dbase.py` runs `INSTALL.CMD` under emu2, terminal G (Heath 89: ESC Y, E, p, q, all handled by our XIOS), 80 x 24, and writes `build/apps/dbase/` with a `.shared` list.
- `python tools/build_pc1640.py --hd` puts every installed application on the hard-disk image.
- `python tools/test86.py --hd --suite dbase --build` **fails on the current kernel** (see below, ticket 26).

## The failure
`CREATE` accepts the structure; the file is left with record length 0 in its header, and `USE` then reports `END OF FILE FOUND UNEXPECTEDLY` / `DISK IS FULL`.

MP/M's BDOS keeps a checksum over parts of an open file control block (drive, name and type, byte 13, and the 16 block-map bytes, with some system state; `CHKSUM_FCB`, `01/FILE1.BDO`) and refuses an operation on a block that no longer matches. Single-user CP/M has no such check. Experiment: the last `OR AL,AL` of `CHKSUM_FCB` changed to `XOR AL,AL` (every block passes; one byte of `BDOS.MPM`). The `dbase` suite then passed in full. That ties the failure to the check; which bytes dBASE alters was not traced. We found no per-program exemption in the 2.0 BDOS source (later MP/M releases have "compatibility attributes"; their exact rules have not been checked here).

## Other observations
- dBASE reads and discards keys that arrive while it is busy, so test text needs a pause after each line.
- emu2 is no reference for dBASE: it treats the file control block as a DOS one and rejects writes ("buffer pointer invalid") once dBASE zeroes byte 14.
