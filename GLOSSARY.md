# MP/M-86 Rebuild

A reproducible rebuild of Digital Research's MP/M-86 2.0 from source, with a custom XIOS for an Amstrad PC1640, bootable under emulation.

## Language

**Vendor source**:
The original Digital Research MP/M-86 2.0 source, kept unmodified. Our changes live outside it as patches or in the XIOS.
Each place we differ from DRI is a **Divergence**, listed in `docs/divergences.md`.
_Avoid_: Upstream, original tree

**XIOS**:
The hardware-specific layer of MP/M-86 that we write for the target machine.
_Avoid_: BIOS (that term belongs to the PC firmware underneath)

**Target**:
The emulated Amstrad PC1640 (8086) on which MP/M-86 boots and is tested, using 86Box.
_Avoid_: Host

**Build host**:
The DOSBox-X environment in which the era cross-tools run and the disk images are assembled.
_Avoid_: Target

**Era toolchain**:
The period tools (PLM86, ASM86, LINK86/LOC86, GENCMD) used to rebuild the system. Modern equivalents are allowed only where an era tool cannot be used.
_Avoid_: Modern toolchain

**Boot image**:
A bootable floppy .IMG or hard-disk image containing MPMLDR, MPM.SYS and the utilities.
_Avoid_: Disk dump

**Done**:
A scripted build from a clean checkout yields floppy and hard-disk boot images that both boot to the MP/M-86 prompt on the target and run at least two concurrent user processes.

**CP/M-86 host**:
The cpm86.exe environment, run on the build host, that executes DRI's CP/M-86-only tools (GENCMD, GENSYS, MPMLDR, RASM86, LINK86).
_Avoid_: CP/M emulator

**BIOS gate**:
The rule in the XIOS that every PC BIOS call runs on a private stack and never overlaps another process's BIOS call.
_Avoid_: BIOS lock, BIOS mutex

**Reserved tracks**:
The first two CP/M tracks of a disk, holding the boot sector and MPMLDR instead of files.
_Avoid_: System tracks, boot area
