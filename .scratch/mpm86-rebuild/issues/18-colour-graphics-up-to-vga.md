# 18: Colour graphics support up to VGA (quality of life, later)

**What to build:** Let programs use graphics modes. The PC1640 has EGA (up to 640x350, 16 colours from 64); VGA (640x480x16, 320x200x256) needs a different machine in 86Box, so first decide the scope: EGA on the PC1640 only, or also a VGA-capable 8086/286 machine profile with its own XIOS variant. Research how graphics should be exposed under MP/M-86 (direct hardware access from a program, a BIOS-style mode-set call, or a GSX-86 style driver; DRI shipped GSX for CP/M-86, check whether it applies to MP/M-86), how the multiple consoles share one display (each console owns a page today; graphics needs a rule for who owns the screen), and the licensing of any candidate component.

**Blocked by:** 10 (console model settled), 08

**Status:** needs-triage

**Priority:** low

- [ ] Research note: options, scope decision (EGA only vs VGA machine profile), console-ownership rule
- [ ] A test program sets a graphics mode, draws, returns to text, and the console state is intact
- [ ] Colour text attributes available to programs on the consoles (precursor)
