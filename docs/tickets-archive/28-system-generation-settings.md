# 28: Change the system generation settings

**What to build:** The owner can change what GENSYS asks (consoles, memory partitions, ...): a settings file the build reads and checks, and a question-and-answer mode like GENSYS's. Documented, including that this is done on the PC because there is no 2.0 GENSYS source.

**Blocked by:** None

**Status:** done (2026-11-30)

- [x] Settings file per image, checked against what the XIOS and boot process support
- [x] `--gensys` dialogue that saves the file and builds
- [x] Console count passed to the XIOS
- [x] Shipped values give the same `MPM.SYS` as before (byte for byte, floppy and hard disk)
- [x] `sysgen` suite in 86Box with changed settings; `docs/sysgen.md`
