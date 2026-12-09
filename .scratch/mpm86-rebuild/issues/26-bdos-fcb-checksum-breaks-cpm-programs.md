# 26: BDOS file control block checksum breaks some CP/M-86 programs (known issue, deferred)

**What is wrong:** dBASE II/86 2.41 can create a database structure but cannot use it: the file is left with record length 0, and `USE` reports `END OF FILE FOUND UNEXPECTEDLY` / `DISK IS FULL`. MP/M's BDOS refuses operations on an open file control block whose checksummed parts a program has changed (`CHKSUM_FCB`, `vendor/dri-src/x/01/FILE1.BDO`); single-user CP/M does not check. With the check switched off (experiment, 2026-11-27) the `dbase` suite passed in full. Evidence and details: `docs/research/dbase.md`.

**Decision (owner, 2026-11-27):** no kernel change for now; so far only dBASE is affected. Come back to this later, sooner if another program shows it.

**Signs that another program has hit it:** it works on single-user CP/M-86 but here fails to write or reopen its own files, with `disk full`, `end of file` or checksum messages although the disk has room. Add the program to this ticket.

**Options when we return** (both change DRI kernel code, which is unmodified so far):
1. Exempt chosen programs only (recommended). Later MP/M releases have "compatibility attributes"; check their exact rules first, then how the 2.0 BDOS would learn a program's attribute.
2. Disable the check for every program: one byte (`OR AL,AL` to `XOR AL,AL` at the end of `CHKSUM_FCB`), but a faulty program could then damage files undetected.

**Not yet known:** which bytes of the block dBASE changes (tracing that may show a narrower fix).

**Reproduce:** `python tools/install_dbase.py`, then `python tools/test86.py --hd --suite dbase --build` (fails until this is fixed; not part of `rebuild.py`).

**Blocked by:** none

**Status:** needs-triage

**Priority:** low

- [ ] Cause traced to the bytes or calls involved
- [ ] Owner has chosen a fix (ADR, since it modifies the kernel)
- [ ] The `dbase` suite passes, and file protection for other programs is as chosen

## Comments

- 2026-12-09: a second program hits it. CIS COBOL (the earlier release, Victor 9000 disk 005): `cobol pi.cbl` and `runs pi.int` stop with `Bdos Err On C: Close Checksum Error`, function 16. The owner does not need it: CIS COBOL Level II works.
