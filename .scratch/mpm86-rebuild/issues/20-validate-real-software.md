# 20: Run real applications on MP/M-86 (validation, later)

**What to build:** Test period software running on the system, in the terminals (the consoles), to find compatibility problems with our XIOS and kernel. Candidates: dBASE II, WordStar and SuperCalc, in their CP/M-86 / MP/M-86 versions. For each: find a legitimate copy (user-supplied or abandonware with a clear status; do not publish these, same rule as the Intel tools), get it running, exercise basic use (WordStar: edit and save a file; SuperCalc: enter formulas, save, reload; dBASE: create a database, add, list, index), and run two at once on the two consoles. Record every failure with a cause (missing BIOS/XIOS call, console control sequences, timing, memory). Console control codes are likely the first issue, since our `conout` handles only CR LF BS TAB FF today and these programs expect a terminal type (ADM-3A / VT52 / IBM PC ANSI), so check each program's installer and decide the terminal type to emulate.

**Blocked by:** needs the user to supply the software (08 done; two consoles are enough to start, 10 not required)

**Status:** needs-info (WordStar works; the other programs need the user to supply them)

**Priority:** low

- [ ] Each program located and its licence status recorded (never added to the repo or `vendor.json` unless redistributable)
- [x] Terminal control sequences supported in the XIOS (or an installer setting chosen) for the programs' needs
- [ ] Each program starts, does its basic task, and saves/reloads data on the hard disk
- [ ] Two different programs running on the two consoles at the same time
- [ ] Findings note in `docs/research/` with the issues and fixes

## Comments

2026-11-26: started with WordStar (owner request). No copy in the repo or `vendor/`. Candidate: WinWorld "WordStar 3.30 for CPM-86" (browser download, https://winworldpc.com/product/wordstar/330); MS-DOS versions will not run. Waiting for the files in `vendor/apps/wordstar/`. Still to do once they arrive: check which terminals the installer (WINSTALL) offers and whether the copy is already set up for one, then add those control sequences to `conout` and a way to copy the files onto the hard-disk image.

2026-11-26: WordStar 3.30 (CP/M-86) installed for the Heath H19 with `tools/install_wordstar.py`; the XIOS handles the codes (`terminal` suite). The `wordstar` suite passes: new file, typed text, ^KD save, file checked from the host. Details and what was not tried: `docs/research/wordstar.md`.

2026-11-26: arrow keys mapped to the WordStar cursor keys for direct readers (`docs/research/wordstar.md`).

2026-11-26: Home, End, Page Up, Page Down, Insert and Del mapped as well.

2026-11-27: two copies of WordStar at once failed with "File Currently Open" on WSMSGS.OVR (owner). Fixed by giving the program files the read-only and system attributes (`.shared`); `wsshare` suite passes. The "two different programs" box still needs a second program.

2026-11-27: "Disk reset denied" when a second WordStar opened a document (owner): the hard disk was classed as removable. `PCHD.DEF` marks it permanent; `wsshare` checks it.

2026-11-27: dBASE II/86 2.41 installs and starts; database operations fail on the BDOS file control block checksum (works with it disabled in an experiment). Owner's decision: no change for now; recorded as ticket 26 (`docs/research/dbase.md`).
