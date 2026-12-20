# Notices and third-party material

The [MIT Licence](LICENSE) covers the **original work** of this project only. This file says what that means, what it does not cover, and whose terms apply instead. It is a summary for readers, not legal advice. The evidence and the open questions are in [`docs/research/licences.md`](docs/research/licences.md).

## Covered by the MIT Licence

Our build and test scripts (`tools/`), test programs (`tests/CTEST.A86`, `tests/SCR.A86`), the boot sector (`xios/BOOT.A86`), the disk definitions (`xios/PC360.DEF`, `xios/PCHD.DEF`, `xios/PCHDLD.DEF`), the documents (`docs/`, `README.md`, `GLOSSARY.md`, `CLAUDE.md`, the issues and the archived tickets in `docs/tickets-archive/`) and the parts of the XIOS and loader BIOS that are the project's own additions for the Amstrad PC1640.

## Digital Research material (not under the MIT Licence)

- **`xios/XIOS.A86` and `xios/LDBIOS.A86`** are derived from Digital Research's example XIOS and loader BIOS for the Intel SBC 86/12, from the MP/M-86 2.0 source. The files keep the original header: *Copyright (C) 1980, 1981 Digital Research, Inc. ... (Permission is hereby granted to use or abstract the following program in the implementation of CP/M, MP/M or CP/NET for the 8086 or 8088 Microprocessor)*. That notice applies to the parts derived from the original, and must stay in the files. Our changes to them are offered under the MIT Licence, but the derived whole stays subject to Digital Research's notice.
- **The MP/M-86 2.0 source, the 2.1 tools (GENSYS, GENDEF, GENCMD) and the other Digital Research files** are downloaded into `vendor/` by `tools/fetch.py` and are not stored in this repository. Digital Research's rights are now held by DRDOS, Inc., which has stated (email of July 2022, published at gaby.de/cpm/license.html) that others have a right "to use, distribute, modify, enhance, and otherwise make available in a nonexclusive manner CP/M and its derivatives". MP/M-86 is not named in that text. The project owner treats the Digital Research material as open source; this has not been independently verified. The earlier Caldera terms allowed non-commercial use and redistribution with all original notices kept.
- **Built disk images** contain Digital Research binaries (and output of third-party tools). They are not published by this project and the repository does not contain any.

## Other third-party material (never stored in this repository)

| Material | Where it comes from | Terms |
|---|---|---|
| Intel PL/M-86, ASM86, LINK86, LOC86, OH86 | downloaded by `tools/fetch.py` (WinWorld, `tsupplis/cpm86-crossdev`) | Proprietary, no licence found. The user must satisfy themselves that they may use their copy. |
| Amstrad PC1640 BIOS ROMs, WD1002A controller ROM | the 86Box `roms` repository | Property of their owners, kept "in the interest of preservation"; no grant. |
| `emu2` (CP/M-86 fork) and the Docker image | built from its GitHub source | GPL-2.0; we run it, we do not include it. |
| 86Box (and, optionally, its source in `vendor/ref/86box`) | github.com/86Box/86Box | GPL-2.0; run as a tool, source used for reference. |
| MP/M-86 and CP/M-86 manuals, disk images supplied by the project owner | various | Reference only, never published. |
| WordStar 3.30, dBASE II, SuperCalc (SC2), supplied by the user | the user's own archives in `vendor/apps` (installed by `tools/install_*.py`) | Proprietary. WordStar's rights holder is unclear ("abandonware"), dBASE II's is probably dBase, LLC, SuperCalc's is uncertain (its trademark lapsed in 2006); this project adds only the wrapping that runs them and claims no ownership of any of them. See `docs/research/licences.md`. Never committed or published. |
| TeleDisk decompression in `tools/td0_to_img.py` | implements the published LZHUF algorithm | Written for this project; no code copied from a third party that we know of. |

## Rules for contributors

- Keep every Digital Research copyright and permission line in files derived from Digital Research code.
- Do not add Intel tools, ROMs, manuals, built images or other third-party binaries to the repository. Add a download entry to `tools/vendor.json` (with the SHA-256 of the file) instead.
- Say where any code or text you add came from if it did not originate with you.
