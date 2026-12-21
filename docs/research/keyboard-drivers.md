# Loadable keyboard drivers and the Num Lock problem (issue #25, 2026-12-21)

Research for issue #25. Findings first, then the design options and a recommendation. Nothing in the XIOS has changed.

## 1. The bug, reproduced with real key presses

Until the `realkeys` suites (issue #38, `tests/keys_host.py`) the bug could not be shown, because the test machine types through the XIOS. Now it can. The script types `abc`, presses Down Down Up (Num Lock off), Num Lock, Down Down Up Left (Num Lock on), Num Lock, Down Up, then dumps console 0's screen (scratch script `.scratch/exp25.py`, which runs the `realkeys` suite with another key script):

| Machine (86Box) | Line on console 0 | |
|---|---|---|
| `pc1640` | `0A>abc2284` | **the bug**: with Num Lock on, Down, Down, Up, Left typed `2`, `2`, `8`, `4` |
| `at286` (Award BIOS) | `0A>abc` | correct: cursor keys never type digits |
| `m24` | `0A>abc` | correct |

So the problem is specific to the PC1640's BIOS (and 86Box's model of its keyboard); the AT and M24 BIOSes handle the separate cursor keys themselves. A driver would only matter on the PC1640. Whether a real PC1640 keyboard behaves like 86Box's model is still unverified: 86Box gives it the table `scancode_pc200` (E0 codes), `machine/m_amstrad.c`.

## 2. Why the XIOS cannot fix it from where it is

- The PC1640 BIOS (v3, `40043.v3`/`40044.v3`, interleaved) does not appear to look for the E0 prefix: a search of the ROM bytes found no `cmp al,0E0h` or `cmp al,0E1h` and no access to 40:96 (the enhanced-keyboard flag byte). That is a byte search, not a full disassembly, so it is evidence, not proof. It treats E0 as an unknown scan code, and the next byte, the keypad code, goes through the normal keypad translation, so the separate Down key (E0 50) comes out as the keypad 2 when the BIOS's Num Lock flag is on. After the BIOS has run there is nothing in its data area that says the key had an E0, so a hook that runs after the BIOS cannot tell a keypad `2` from a separate Down.
- Our INT 09h hook (`kbdint` in `xios/XIOS.A86`) runs the BIOS handler first and looks at the key it stored. A hook that runs before the BIOS has to read port 60h to see the E0. In 86Box's Amstrad keyboard every read of port 60h takes the next byte off its queue (`kbd_read` sets `key_waiting` from the queue and returns the current byte), so a second read by the BIOS loses the byte after the E0 (the earlier attempt, `docs/research/wordstar.md`). On real hardware port 60h is a latch and can be read twice; only the emulator loses bytes.
- 86Box adds a "fake shift" (E0 2A ...) around the separate keys when its own Num Lock flag is on, so the byte sequence is up to four bytes long per key.

## 3. Is there an installable-driver facility in MP/M-86 2.0?

No. From the System Guide notes (`docs/research/mpm86-system-guide-notes.md`) and the source: the XIOS is one module that GENSYS links with the kernel at build time, together with the RSPs chosen there (`TMP`, `CLOCK`, `MPMSTAT`, and ours, `STATUS`). There is no run-time table of device drivers, and, as far as the notes and source show, no way for a transient program to keep memory beyond its own partition. The XIOS owns INT 08h and INT 09h (`xios/XIOS.A86`, the vectors set at start-up), and a program that takes over INT 09h would leave a dangling vector when its partition is reused.

## 4. Options

| Route | What it is | Verdict |
|---|---|---|
| A. A transient program takes over INT 09h | a `.CMD` that stays resident | Not possible safely: its memory is an ordinary partition, freed when the program ends. |
| B. A resident system process (RSP) | built in by GENSYS like `STATUS` | Possible, but an RSP runs as a process with its own stack: it can poll or wait, not serve an interrupt. It would need the XIOS to call into it. |
| C. A far-pointer hook in the XIOS | a table that a loader fills in | Needs a place for the driver's code to live (route B, or the XIOS data area), and the same dangling-pointer problem when the loader's memory goes. |
| D. A keyboard module chosen when the system is built | `xios/KBDXT.A86`, included by a `sysgen` setting (`keyboard = bios` (default) or `keyboard = xt`) | The XIOS is already built for each machine; this adds no run-time machinery, is checked by `check.py` like the other settings, and with the default the code is not even assembled in. |

**Recommendation: D.** Run-time loading buys nothing here: the machines differ at build time (the PC1640 needs it, the AT and M24 do not), and routes A to C each need a safe place to keep resident code, which MP/M-86 2.0 does not provide. "The XIOS keeps its present BIOS keyboard handling as the default" is then literally the default setting.

## 5. What the module would have to do

1. Read port 60h **once** per interrupt (the only reader), and recognise E0, and the fake shifts around it (E0 2A, E0 AA, E0 36, E0 B6), as one sequence.
2. For an E0-prefixed cursor, editing or navigation key (make codes 47 48 49 4B 4D 4F 50 51 52 53): store the key in the BIOS ring buffer the way the autotype text does (`putkey`: AL = 0, AH = scan code), whatever Num Lock says. Ignore its break code and the fake shifts.
3. Everything else must still reach the BIOS. The BIOS re-reads port 60h and gets the same byte (`kbd_read` returns the current byte, `pa`, again); the loss is only that our read also moves the next queued byte into `key_waiting`, so a byte is lost when two or more bytes are already queued behind the current one. That is a risk for fast typing and for the extended sequences themselves (which we consume without calling the BIOS), and it has to be measured: the `realkeys` harness can now type many keys and compare.
4. A **complete** replacement of the BIOS handler would avoid the double read, but means our own scan-code tables, and the PC1640's BIOS tables may be for a non-US layout (not checked): too risky without the BIOS's own tables. It is not recommended.

## 6. Open questions for the owner

- Is the bug worth fixing, given that it occurs only on the PC1640 in 86Box (not on the AT or the M24) and is not known to occur on a real PC1640? The alternative is to document it as a limitation (README and `docs/research/wordstar.md` already do).
- If so, build the experiment: `xios/KBDXT.A86` behind `keyboard = xt` (default `bios`), tested with a `numlock` real-key suite based on the script above (the line must read `0A>abc` and a typed run of 200 mixed keys must not lose any). If the double-read losses show up, the answer is "not fixable without a full replacement" and the ticket ends as a documented limitation.
- Per-program key mappings (also mentioned in the issue) are a separate question: they belong in `curskey` (`xios/CONOUT.A86`), not in a driver, and are not touched here.
