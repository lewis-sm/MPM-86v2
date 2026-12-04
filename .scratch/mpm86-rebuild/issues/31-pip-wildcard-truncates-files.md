# 31: PIP wildcard copy loses the first 16K of larger files

**What happens:** `pip c:=b:*.*` (any wildcard source) writes only the part after the first 16K of every file bigger than 16K. No error is shown, and `[v]` does not catch it. Copying a file by name is correct.

**Blocked by:** None

**Status:** done (2026-12-04)

**Priority:** high (silent loss of data)

## Cause

DRI's `08/PIP.PLM`, `MULTCOPY`: the name and the next bytes of the directory entry found by search are copied into both FCBs (`source.fcb(1)` to `(15)`), then only `odest.fcb(12)`, the destination's extent number, is set to 0. On a drive whose directory entry covers more than 16K (`EXM` above 0: all of ours), the entry returned for a file over 16K has extent number 1, so the source is opened 16K in. `source.fcb(12)` is reset only on the `[a]` (archive) path.

The likely fix is one line, `source.fcb(12) = 0;` after the two `CALL MOVE` lines, applied through `SOURCE_FIXES` in `tools/build_utils.py` (done: change D1, `docs/divergences.md`).

## Seen

86Box, 2026-12-04, a 26,368-byte file with every record different: the copy was 9,984 bytes, the part from offset 16,384. The same from a 360K floppy and from hard disk to hard disk (another user area), with and without `[v]`, with our rebuilt PIP. The copy by name was whole. The 2.1 `PIP.CMD` was also tried and left no copy; not looked into.

## Acceptance

- [x] Decision recorded
- [x] A test copies files over 16K (and over 32K) with a wildcard and compares them
- [x] Other utilities that take names from a directory search (`ERAQ`, `SET`, `STAT`) checked for the same mistake
- [x] The warnings in `README.md` and `docs/disk-tool.md` removed once fixed

## Comments

- 2026-12-04: owner: we keep 32K an entry, so PIP is to be fixed, with comments in the changed source tracing to the original, and the divergence documented. Done as D1 in `docs/divergences.md`; the `hddrives` suite copies a 26K and a 40K file with a wildcard. Other utilities, by a text search only: `ERAQ` copies just the name from a directory entry; no similar copy found in `SET` or `STAT`.
- 2026-12-04: `hddrives` (both wildcard checks), `utils` and `hdfull` pass with the fixed PIP.
