# 20: Run real applications on MP/M-86 (validation, later)

**What to build:** Test period software running on the system, in the terminals (the consoles), to find compatibility problems with our XIOS and kernel. Candidates: dBASE II, WordStar and SuperCalc, in their CP/M-86 / MP/M-86 versions. For each: find a legitimate copy (user-supplied or abandonware with a clear status; do not publish these, same rule as the Intel tools), get it running, exercise basic use (WordStar: edit and save a file; SuperCalc: enter formulas, save, reload; dBASE: create a database, add, list, index), and run two at once on the two consoles. Record every failure with a cause (missing BIOS/XIOS call, console control sequences, timing, memory). Console control codes are likely the first issue, since our `conout` handles only CR LF BS TAB FF today and these programs expect a terminal type (ADM-3A / VT52 / IBM PC ANSI), so check each program's installer and decide the terminal type to emulate.

**Blocked by:** 08, 10 (consoles); needs the user to supply the software

**Status:** needs-info

**Priority:** low

- [ ] Each program located and its licence status recorded (never added to the repo or `vendor.json` unless redistributable)
- [ ] Terminal control sequences supported in the XIOS (or an installer setting chosen) for the programs' needs
- [ ] Each program starts, does its basic task, and saves/reloads data on the hard disk
- [ ] Two different programs running on the two consoles at the same time
- [ ] Findings note in `docs/research/` with the issues and fixes
