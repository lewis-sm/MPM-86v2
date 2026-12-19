# 38: Real keystrokes and Alt-F-key console switching on the AT

**What to build:** Show that the XIOS keyboard path works with real key presses on the emulated 286 AT (`at286`), including Alt-F1 to Alt-F10 console switching.

**Found while:** ticket 22. Every suite types its text through `AUTOTYPE` in the XIOS, so the keyboard interrupt, the scan-code handling and the Alt-F-key switch have only been run on the PC and M24 keyboards, never on the AT keyboard controller that 86Box models for `award286` (`keyboard_type = keyboard_at`). The AT keyboard sends scan code set 2 through the controller, which translates it to set 1 unless translation is off. Whether the XIOS sees the same codes as on an XT is not checked. The findings note is `docs/research/at286.md`.

**Design points to settle first:**
- How to send real keys: 86Box has no key-injection command on the harness side, so either a manual checklist run with `test86.py --run --machine at286`, or injected scan codes through the keyboard controller (related to ticket 25's check with injected scan codes).
- What to cover: letters, Shift, Ctrl-C, Backspace, Enter, the function keys, Alt-F1..F10 console switching, and the number pad and cursor keys (which the XIOS may treat differently on an AT's extended keyboard; ticket 25).

- [ ] A checklist of keys and expected effects written in `docs/research/at286.md`
- [ ] Run by hand on `at286` (floppy and hard disk), results recorded
- [ ] Alt-F1..F10 switch consoles; a failure is explained or fixed
- [ ] If automated (injected scan codes), a `test86.py` suite or option added and listed in `docs/machines.md`

**Status:** needs-triage

**Priority:** low

**Blocked by:** nothing (overlaps ticket 25)

## Comments
- 2026-12-18: Ticket written from the end-of-session review of ticket 22.
