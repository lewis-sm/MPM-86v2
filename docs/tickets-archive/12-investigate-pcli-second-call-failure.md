# 12: Investigate why a second P_CLI call fails (optional)

**What to build:** An explanation (and a fix if one is cheap) of why a program's second P_CLI call returns error 0x20 after the first call succeeded: console ownership, the CLI queue, or something in our XIOS. Today a program cannot start two other programs itself; knowing why decides whether that is expected MP/M behaviour or our bug.

**Blocked by:** None (can start immediately)

**Status:** done (2026-12-07), by reading the source; no experiment run

**Priority:** low (optional)

- [x] The error's meaning is established from the source or a small experiment
- [x] Recorded as expected behaviour, or fixed with a test that starts two programs from one (expected behaviour; no test of two programs from one added)

## Finding

0x20 (32) is `e_not_owner` (`x/02/ERR.DEF`: "not owner of resource"). The kernel returns it in two places only, both in `x/03/CONSOLE.CIO`: `ciodetach` and `conassign_entry`. P_CLI ends with step 11 in `x/02/COMMAND.SUP` (`cli_fload`): the new process is created, then the console is assigned to it through F_CONASSIGN. `conassign_entry` refuses (0x20) when the console is attached to a process that is neither free nor the caller.

So the second P_CLI fails because the caller no longer owns its console: the first program started took it (assigned to it, or attached by itself), and MP/M lets only the owner hand a console on. This is MP/M behaviour in DRI's kernel, not our XIOS (it never touches console ownership). In the failing call the program has already been created, so only the console assignment is refused.

Not confirmed by an experiment. To start two programs from one, the starter must own the console again when it calls (or the first program must release it, C_DETACH) before the second P_CLI.
