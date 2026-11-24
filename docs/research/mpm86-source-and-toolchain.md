# MP/M-86 2.0: source, toolchain and build research

Research date: 2026-11-23. Confidence tags: **[V]** verified from a fetched page, **[S]** from a search snippet or secondary summary only, **[U]** unverified (author's background knowledge or inference). Several pages (cpm.z80.de, web.archive.org) could not be fetched here (expired TLS certificate / fetch blocked); items depending on them are marked.

## Summary and recommendations

1. **Source exists and matches the CLAUDE.md claim about disks.** `mpm862sr.zip` (560K) holds 11 8" SSSD disks (labelled 01-11) of MP/M-86 2.0 sources. The archive page says disks 1-6 are meant to compile "on a micro" and 7-11 "for the VAX". The labels are handwritten, so these are probably work disks, not a clean release. [V] https://cpm.retropc.se/cpm/source.html
2. **Licence is murky, not a clean open-source grant.** Caldera (1997) then Lineo (19 Oct 2001) allowed redistribution/modification of DRI CP/M and MP/M family files, but only via the "Unofficial CP/M Web Site" (Tim Olmstead, later Gaby Chaudry's site). A July 2022 statement by Bryan Sparks (DRDOS, Inc.) gave non-exclusive rights to "CP/M and its derivatives". Whether MP/M-86 is covered is not stated in anything fetched. Keep sources private/non-redistributed in this repo (fetch scripts only, no committed copies) unless legal confirms. [S/V, see section 2]
3. **There is no MP/M-86 for the IBM PC from DRI.** Every source says MP/M-86 shipped for Altos, CompuPro, Dynabyte, Zenith Z-100 etc., never for the IBM PC; DRI's PC product was Concurrent CP/M-86 (CCP/M-86). So this project must write a **new XIOS** for the PC1640. The best reference XIOS code is in the CCP/M-86 source (`ccpmv31.zip`, includes an IBM PC XIOS) plus the Amstrad PC1512 DOS Plus XIOS documentation. [V]
4. **Toolchain is the hard part.** The sources were built with Intel PL/M-86, ASM86 (or DRI RASM86), LOC86/OH86 or LINK86, then DRI GENCMD (a CP/M-86 program). PL/M-86 and Intel ASM86/LOC86/OH86 run on DOS (Intel DOS builds exist) or ISIS; GENCMD, GENSYS, MPMLDR, RASM86 and LINK86 are CP/M-86 programs and need either a CP/M-86 emulator (cpm86.exe, emu2, PCE) or a booted CP/M-86 image. A proven community recipe exists for CCP/M 3.1 (section 3). [V/S]
5. **Emulator choice: use 86Box as primary, PCE as a good cross-check, DOSBox-X for the build/cross-dev side only.** 86Box has an explicit PC1640 machine (BIOS `roms/machines/pc1640/40100`). DOSBox-X's machine list shows `amstrad` is valid; whether it is PC1512 or PC1640 and whether a custom CP/M-style boot sector works were not confirmed. DOSBox-X does try to boot non-bootable raw diskette images, but its image guide is DOS/FAT-centric.
6. **Suggested staged plan.**
   - (a) Run a known-good CP/M-86 or CCP/M-86 image in 86Box PC1640 to prove the media format and boot path.
   - (b) Build the toolchain under DOSBox-X plus emu2/cpm86.exe, starting with GENCMD and one PL/M module, mirroring Steve Dubrovich's CCP/M recipe.
   - (c) Bring up MP/M-86 from the manual's DDT-86 "test MP/M under CP/M-86" approach, then write the PC1640 XIOS starting from the CCP/M-86 PC XIOS.
   - (d) Add hard-disk boot last (PC1640 HD controller at I/O 320h, IRQ5, DMA3, ROM at C8000h).
7. **Key risk:** PL/M-86 for building the BDOS/RTM/SUP etc. (Intel's compiler is the practical choice; the DRI version was lost per Randy McLaughlin). Prebuilt MP/M-86 .CMD/.SYS binaries (WinWorld) for CompuPro/Altos could avoid recompiling the kernel; only the XIOS must be new. This is a strong shortcut worth considering (**[U]**, depends on whether the binary distribution includes relinkable modules, which GENSYS expects).

## 1. Where the source and binaries come from

| Item | Location | Notes |
|---|---|---|
| MP/M-86 2.0 sources, 11 disks | `mpm862sr.zip`, 560K, in the "MP/M-86" section of https://cpm.retropc.se/cpm/source.html (mirror of Unofficial CP/M archive; original is cpm.z80.de) | Disks 1-6 "to compile on a micro", 7-11 for "the VAX". Label scan `mpm8620_cover.jpg`. Marked new 03/22/2004 in the barnyard mirror https://discmaster.textfiles.com/file/19793/2015.02.ftp.barnyard.co.uk.tar/ftp.barnyard.co.uk/cpm/DRI-archive/source.html . [V] |
| In-house DRI disk images | `lastdri.zip`, 6.8M (`autometer/DRI/lastdri.zip` on the same site) | Includes disks 12/13 "MP/M 86 2.0 Control Disks (Oct 1981)", 14 "in house" 2.0 copy, 15 OEM redistribution for Altos, 16 "MP/M 86 Kernel Source V2.0 except BDOS", 19 shared code, 20 "V2.1 test site release (May 1982)", 22 MP/M-86 test with CP/M-86 system disk. Some content unreleased/being debugged. Teledisk images. [V] same URL |
| Concurrent CP/M-86 2.0 sources | `ccpmsrc.zip` (196K), `ccpm8620.zip` (1.74M, "complete distribution dated July 5, 1983, mainly PL/M sources plus compilation tools") | [V] same page |
| Concurrent CP/M-86 3.1 sources | `ccpmv31.zip` (796K), 12-disk set from 1984 "including the IBM PC and CompuPro XIOS" | Best PC XIOS reference. [V] same page |
| CP/M-86 1.1 sources, IBM PC/XT CBIOS | `c8611src.zip`, `cpmdev.zip` (disassembled CBIOS for PC/XT) | [V] same page |
| MP/M-86 binaries | WinWorld: "Digital Research MPM-86 2.0 Source.7z" (535 KB) and "MPM-86 2.1 [CompuPro MPM 8-16 V2.1F] (8-inch SSSD).7z" (119 KB) | https://winworldpc.com/product/mp-m [V]. WinWorld is a preservation site; its licence status is not clearer than the above. |
| Binaries archive (original) | http://www.cpm.z80.de/binary.html | Fetch failed (certificate expired); a search hit confirms the page exists. Contents not verified here. [S] |
| Manuals | Bitsavers `pdf/digitalResearch/mpm-86/`: `MPM-86_Users_Guide_Sep81.pdf` (7.2M), `MPM86_pgmr_Sep81.pdf` (16M) https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/mpm-86/ [V] | **The MP/M-86 System Guide was not found at Bitsavers** (only two files in that directory). Wikipedia cites "MP/M-86 Operating System - System Guide (corrected 1st ed.)", DRI, Oct 1981 (Sept 1981 in brackets) https://en.wikipedia.org/wiki/MP/M [V]. |
| Related manuals | MP/M II System Implementor's Guide (1981, Aug 1982), CP/M-86 System Guide (Jun 1981/Jun 1983), CP/M-86 IBM PC (Mar 1982) at https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/ (dirs `mpm_II`, `cpm-86`, `concurrent_cpm`); CompuPro 8-16 MPM Technical Manual (Jun 1983) https://www.bighole.nl/pub/mirror/www.bitsavers.org/pdf/compupro/15040_Compupro_8-16_MPM_Technical_Manual_and_Installation_Procedures_198306.pdf (the URL returned 404 when fetched; another copy, `MPM_Technical_Manual_and_Installation_Mar84.pdf` at deramp.com, is a scanned 48-page image PDF with no text layer); Monarch MP/M-86 User's Guide 1983 https://www.bitsavers.org/pdf/dynabyte/411149B_Monarch_MPM-86_Users_Guide_1983.pdf [S] |
| Computer History Museum | Holds early DRI CP/M source (https://computerhistory.org/blog/early-digital-research-cpm-source-code/) and a CP/M-86 manual; no MP/M-86 source was found there. [S] |
| GitHub mirrors | A search surfaced https://github.com/tsupplis/cpm86-kernel, https://github.com/tsupplis/cpm86-hacking, https://github.com/tsupplis/cpm86-crossdev (CP/M-86 tooling/demos, not MP/M-86 source). I did not find an official DRI GitHub mirror of MP/M-86. [S/V] |

**Verification of "disks 1-6 native, 7-11 VAX":** confirmed by the archive page text, with the caveat that it is the archive curator's reading of handwritten labels. Separately, a comp.os.cpm post by Randy McLaughlin on CCP/M 3.1 says the same split: part built on a PC with ASM86, part compiled on a VAX with PL/M https://groups.google.com/g/comp.os.cpm/c/yIeif4BgYYo [V]. The VAX is therefore a historical build machine, not a requirement; Intel PL/M-86 under DOS/ISIS is the practical substitute.

## 2. Licensing

- 1997 onward: Caldera permitted redistribution and modification of all original DRI files, including source, for the CP/M and MP/M families, through Tim Olmstead's Unofficial CP/M Web Site. Lineo refreshed/expanded the licence on 19 Oct 2001. https://en.wikipedia.org/wiki/MP/M and https://www.theregister.com/2001/11/26/cp_m_collection_is_back [S/V]
- After Olmstead's death his licence lapsed and Bryan Sparks "provided another license" to Gaby Chaudry's site (cpm.z80.de). In 2022 Sparks granted "nonexclusive" rights to "CP/M and its derivatives" without naming a distributor, and re-asserted DRDOS, Inc. ownership of "Digital Research assets". The retrotechnology author states CP/M "is not abandoned software and not in the public domain". https://retrotechnology.com/dri/d_dri.html [V]
- The Register (Liam Proven, July 2022): a "new, more permissive license" lets people modify or redistribute CP/M; the article does not mention MP/M. https://www.theregister.com/2022/07/15/cpm_open_source/ [V]
- Slashdot/retro-comp commentary: the 2001 licence applied only "as part of the unofficial CP/M web site", i.e. not free for bundling into other projects. https://news.slashdot.org/story/01/11/27/1931237/lineo-frees-cpm and https://groups.google.com/g/retro-comp/c/MXwfW8YREeQ [S]
- Wikipedia states MP/M is "now under a BSD-like license"; I treat this as unreliable for MP/M-86 specifically. [S]
- The full licence texts at http://www.cpm.z80.de/license.html could not be fetched (certificate expired). **Not verified: whether the licence explicitly names MP/M-86.** Practical advice: do not commit DRI source/binaries to a public repo; keep a fetch script and checksums.
- Third-party tools have their own terms: Intel PL/M-86 and ASM86/LOC86 are Intel proprietary abandonware (WinWorld lists "Intel PLM Compiler" 2.7 DOS and 3.1, https://winworldpc.com/product/intel-plm-compiler ). [S]

## 3. Languages and tools

Evidence of what the sources need (comp.os.cpm thread on CCP/M 3.1, Randy McLaughlin / Steve Dubrovich, https://groups.google.com/g/comp.os.cpm/c/yIeif4BgYYo [V]):

- Source is a mix of PL/M-86 and 8086 assembly (A86 files). The comments in `BDOS.A86` (`RASM86 bdos`, `LINK86 bdos.con = bdos`) point to **DRI RASM86 + LINK86** (CP/M-86 tools), not Intel ASM86. ASM86 failed on the `include` lines in that thread.
- The PL/M, ASM86, LOC86 and OH86 command parameters embedded in the sources match the VAX build commands; only destination syntax changed for a PC. Dubrovich built on Windows 95 with batch files using Intel tools (LOC86, OH86) from an Intel tools archive, then ran `gencmd.cmd` under the **cpm86.exe** emulator to produce `.CMD`. He rebuilt GENCMD itself as a test.
- "The original PL/M-86 compiler is lost; the one on Gaby's site is the wrong version." Another PL/M compiler on Gene's retroarchive was suggested. That quote is from the poster and is unverified beyond it.
- OS components (e.g. `sup.con`, `rtm.con`) are built separately and combined by `genccpm` (Concurrent equivalent of MP/M-86's GENSYS).

| Tool | Origin | Host | Notes |
|---|---|---|---|
| PL/M-86 (PLM86) | Intel | ISIS-II originally (manual: https://mark-ogden.uk/files/intel/msdos/DOS%20IO%20Lib/DevTools/Plm86Tools/PLM_86.pdf); DOS builds exist (WinWorld v2.7, 3.1) | DRI used PL/M-86 V2.0 on a VAX (comp.os.cpm). [S] |
| ASM86 | Intel | DOS/ISIS | Alternative to RASM86. |
| LOC86, OH86 | Intel | DOS/ISIS | Locator and object-to-hex. OH86 produces Intel HEX, which GENCMD then converts. [V per thread] |
| RASM86, LINK86, LIB86, GENCMD, DDT86, PIP | DRI, CP/M-86 distribution | CP/M-86 programs; some DOS builds of RASM86/linker exist per Randy McLaughlin (offered via Gene's site) | `tsupplis/cpm86-hacking` says ASM86+GENCMD "needs to be done on CP/M environments" and lists PL/M-86 as "only cross compilation from DOS". https://github.com/tsupplis/cpm86-hacking [V] |
| GENSYS | DRI, MP/M-86 distribution | MP/M-86 or CP/M-86 | Interactive; produces `MPM.SYS`. Per Users Guide Sep81: MPMLDR and XIOS must be customised and GENSYS from the System Guide used to build MPM.SYS. [S] |
| MPMLDR | DRI | boot loader; also needs a customised LDBIOS ("loader BIOS"/XIOS-loader parts) [U for 86 specifics; MP/M II analogue: Implementors Guide] |
| GENDEF | Not an MP/M-86 tool as far as I could find (it is a CP/M-80/CP/M Plus disk-definition generator). [U] |
| DSKMAINT, HDMAINT | Not verified to exist for MP/M-86. DSKMAINT/HDMAINT are Concurrent/CP/M-86 Plus-era utilities [U]. For image creation use PC-side tools (DOSBox-X IMGMAKE, 22DISK, raw `dd`). |

CP/M-86 emulation on a modern host: `cpm86.exe`/`ame86.exe` (rudimentary), `emu2` ("most excellent CLI emulator for DOS and CP/M-86"), PCE (full PC emulator) all per https://github.com/tsupplis/cpm86-hacking [V].

## 4. Real build procedure (what the manuals say) and what could and could not be verified

The MP/M-86 System Guide text could not be retrieved (not at Bitsavers; the CompuPro PDF is image-only). The following is assembled from:
- MP/M-86 Users Guide Sep81 (via search snippet): MPM.SYS must be produced by GENSYS; MPMLDR and XIOS must be customised for the hardware. [S]
- MP/M II Implementors Guide: GENSYS prompts for system parameters with defaults, producing MPM.SYS; MPMLDR loads MPM.SYS and shows a memory map. https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/mpm_II/MPM_II_System_Implementors_Guide_Aug82.pdf [S, analogue only]
- comp.os.cpm (Steve Dubrovich): the System Guide describes bringing up a test MP/M under CP/M-86 using DDT-86 ("nontrivial") https://groups.google.com/g/comp.os.cpm/c/P60zfPwsQRA [S]
- Monarch/Dynabyte MP/M-86 docs show GENSYS asking for system-file drive and destination drive, then each parameter. [S]

Likely high-level flow (**[U]**, to be confirmed by reading the System Guide chapters on XIOS and GENSYS):
1. Write/assemble XIOS (`XIOS.A86` via RASM86 or ASM86) with the supplied XIOS header/data segment conventions.
2. Produce `.H86`/`.CMD` modules for each kernel piece (RTM, SUP, MEM, BDOS, CLI/TMP, etc.) by PLM86/RASM86, LOC86/LINK86, OH86 and GENCMD.
3. Run GENSYS on CP/M-86/MP/M-86 to combine the modules plus the XIOS and configuration (memory segments, number of consoles, tick rate, etc.) into `MPM.SYS`.
4. Customise MPMLDR/loader BIOS, place the loader on the boot tracks, put `MPMLDR.CMD` and `MPM.SYS` on the disk. MP/M-86 boots by loading `MPMLDR` which loads `MPM.SYS`.
5. Run command utilities (`*.CMD`) built from PL/M with GENCMD.

## 5. XIOS customisation

- An XIOS is not a CP/M BIOS jump table: it has "a short header" with cold-start (BOOT), a function dispatcher (DISP) with function number in AL and parameters in CX/DX or on the stack, and a data segment address. Required services: character console/list/aux I/O and status; disk drive select/login (return DPH), sector read/write, flush; polling; plus system-call hooks used by the multitasking kernel (interrupt vectors, tick handler, dispatch). https://seasip.info/Cpm/dosplus_xios.html [V]. That page describes DOS Plus/PCP-M-86 specifically; MP/M-86's XIOS has extra concurrent-OS entries (polling, dispatcher/flag set-wait, tick/BDOS interrupt vector setup) [U for exact list; read the System Guide and the CCP/M-86 XIOS source].
- Reference code: CCP/M-86 3.1 source incl. IBM PC XIOS (`ccpmv31.zip`); CP/M-86 PC/XT CBIOS disassembly (`cpmdev.zip`); Amstrad PC1512 DOS Plus XIOS (per Seasip page that each platform ships its own XIOS). DOS Plus is a CP/M-86 Plus derivative: https://seasip.info/Cpm/dosplus_xios.html [V].
- Community remarks: Barry Watzman wrote a commercial MP/M-86 for the Zenith Z-100 in 1983 and says adapting an existing IBM PC XIOS to XT is "fairly straightforward" but a new XIOS from scratch is "months-long expert task" (comp.os.cpm, https://groups.google.com/g/comp.os.cpm/c/ellm08UrJT0 [V]). Another poster: "non-IBM versions of MP/M-86 will not run on an IBM or clone" (same thread).
- Existing community PC/XT ports for MP/M-86 specifically: none found. Related: `tsupplis/cpm86-hacking` notes a patched Concurrent XIOS with EGA/VGA support https://github.com/tsupplis/cpm86-hacking [V].

## 6. Amstrad PC1640 hardware and emulators

Hardware (Amstrad PC1640 Technical Reference, Seasip HTML https://seasip.info/AmstradXT/1640tech/section1.html ; PDF https://indrekis.github.io/retrocomputing/ibm_pc_compat/files/Amstrad1640/PC1640_Technical_Reference_Manual.pdf ) [V unless noted; first 100,000 of 149,778 characters of the Seasip page were read]:

- CPU: Intel 8086-2 at 8 MHz, optional 8087; 16-bit memory bus, 8-bit 4 MHz peripheral bus.
- Memory: 640K RAM 00000-9FFFF; video RAM A0000-BFFFF; IGA ROM C0000-C7FFF; hard disk ROM C8000-C9FFF; extra HD ROMs CA000+; system ROS FC000-FFFFF.
- Chips and I/O: 8237 DMA 000-00F (page regs 081-083); 8259 PIC 020-021; 8253 PIT 040-043 (1.193 MHz); emulated 8255-style keyboard ports 060-066; MC146818 RTC 070-071; mouse 078/07A; NMI mask 0A0; parallel 378-37A; 8250 UART 3F8-3FF (IRQ4); FDC at 3F2-3F5 (NEC 765-compatible), DMA ch2, IRQ6.
- Hard disk: **not on the motherboard**. Expansion HD controller at 320-32F, DMA ch3, IRQ5, ROM at C8000. (Search results state the HD models used a "hard card"; the controller type was not named in the sources I read. Prior knowledge says WD-type XT controller; [U].)
- Interrupts: IRQ0 timer, IRQ1 keyboard, IRQ2 RTC, IRQ3 spare/COM2, IRQ4 UART, IRQ5 HDC, IRQ6 FDC, IRQ7 printer; vectors 8-15.
- Video: internal graphics adapter (IGA), EGA-compatible with CGA, MDA, Hercules, Plantronics emulation; CRTC at 3B4 (mono) or 3D4 (colour); BIOS modes 0-7 and 13-16. CP/M-86 PC XIOS uses CGA-style text; check IGA CGA mode compatibility.
- Floppy: the embedded controller only handles low-density media, so use 360K/720K images (https://dosdays.co.uk/topics/amstrad_pc1640_pt2.php [S]). 1.44MB images are not appropriate for a faithful PC1640 boot floppy.
- Note: MAME's PC1640 driver emulates an NEC V30 and is imperfect: https://wiki.mamedev.org/index.php/Driver:pc1640 [V]. Not recommended as the reference emulator.

Emulators:

- **86Box**: has an Amstrad PC1640 machine. Source `src/machine/m_amstrad.c` loads BIOS ROM `roms/machines/pc1640/40100` and models EGA video with CGA/Hercules emulation (user supplies ROMs; ROM pack is separate). https://github.com/86Box/86Box/blob/master/src/machine/m_amstrad.c [V, partial file]. 86Box docs list raw/HDI/HDX/VHD hard disk images https://github.com/86Box/docs/blob/v3.3/hardware/diskimages.rst [S]; storage controller list includes MFM/RLL/ESDI/IDE cards for XT-class buses https://86box.readthedocs.io/en/v4.1/settings/storage.html [S]. No page confirmed which specific HD controller card to attach to the PC1640 for an HDC at 320h. Also, the Restless-systems timeline shows CP/M-86 1.1 for IBM PC booting in 86Box https://wiki.restless.systems/wiki/CP/M-86_Timeline [S].
- **DOSBox-X**: `machine=` accepts `amstrad` (plus mda, cga, hercules, tandy, pcjr, olivetti, m24, att6300, pc3270, ega, mcga, vgaonly, svga_*, pc98 ...) per https://raw.githubusercontent.com/joncampbell123/dosbox-x/master/dosbox-x.reference.conf [V, first 100K chars of 121K]; `cputype` accepts `8086`, `8086_prefetch`, `80186`. It is a DOS-compat environment with its own BIOS, not an exact PC1640. Boot: `boot file.img` or `imgmount a x.ima` then `boot a:`; it tries to boot diskettes even if non-bootable; only first primary partition mounted on hard disk images; `-fs none` handles unsupported filesystems; formats not supported include IMD, TD0 (so convert CP/M-86 media to raw IMG). https://github.com/joncampbell123/dosbox-x/wiki/Guide%3AManaging-image-files-in-DOSBox%E2%80%90X [V]. Not confirmed anywhere: whether an XIOS driving BIOS INT 13h (and its own timer/IRQ handlers, which MP/M-86 requires) runs reliably under DOSBox-X's emulated BIOS. **I recommend 86Box for the actual boot target** and DOSBox-X only for cross-dev scripting and image generation. The release note 2026.08.31 mentions floppy INT 13h CHS fixes https://dosbox-x.com/release-2026.08.31.html [S], which suggests INT 13h floppy fidelity was recently still changing.
- **PCE** (pce-ibmpc): used by CP/M-86 community (tsupplis) as the "excellent" emulator for CP/M-86 on XT-class hardware https://github.com/tsupplis/cpm86-hacking [V]. It models IBM PC/XT/clone machines, not specifically the PC1640 [U], but is a useful cross-check for an XT-style XIOS.

## 7. Known projects that booted MP/M-86 in an emulator

None found. Searches (including 86Box/PCE/MAME/Bochs combinations) returned no report of MP/M-86 booted on an emulated PC. Related successes: CP/M-86 1.1 for IBM PC in 86Box (Restless wiki, [S]); Bochs works for CCP/M-86 disk images with boot-check off per a comp.os.cpm post [S]; a user got CCP/M-86 booting from a 40 MB IDE drive on a 386 (Cliff Bedore, comp.os.cpm P60zfPwsQRA, [V]). Concurrent CP/M-86 and Concurrent DOS do run on IBM clones; MP/M-86 does not without a new XIOS (Jack Peacock, Richard Plinston in the same threads). CompuPro 8-16 or Altos machine emulation (MAME does not have an obvious CompuPro S-100 8086 driver; unverified) would be an alternative route to a first boot of the prebuilt binaries, **[U]**.

## Corrections to CLAUDE.md

1. "Disks 1-6 ... disks 7-11 ... historically a VAX": correct as to labels, but these are 8" work disks of uncertain completeness; the sources are not a polished release. Also the build is not simply "compile the Disks 1-6"; the PL/M parts for the kernel need Intel PL/M-86.
2. "Download the official Digital Research Source Code": there is no single official download. Sources are on the Unofficial CP/M archive (cpm.z80.de, mirror cpm.retropc.se) under a licence whose applicability to MP/M-86 is unverified.
3. `PLM86.EXE`, `ASM86.EXE`/`RASM86.EXE`, `LINK86.EXE`/`LOC86.EXE`, `GENCMD.EXE`/`OH86.EXE`: the `.EXE` naming is misleading. Intel PLM86/ASM86/LOC86/OH86 have DOS builds; DRI RASM86, LINK86, GENCMD, GENSYS, MPMLDR are CP/M-86-hosted `.CMD` programs, so they need a CP/M-86 emulator or booted CP/M-86 (e.g. cpm86.exe, emu2, PCE, or a CP/M-86 image in 86Box). OH86 is an Intel object-to-hex tool, not a "linker output converter" for DRI's LINK86, and is used in the Intel-tool chain before GENCMD.
4. `PLM86 ABORT.PLM OPTIMIZE(3) LARGE`: PL/M-86 does have OPTIMIZE(n) and size-model controls (LARGE/COMPACT/SMALL/MEDIUM), but the exact flags used in the DRI build are in the source's build/instruction files; use those, not the CLAUDE.md line. [U for exact correctness]
5. "Unlike standard CP/M-86 which boots monolithic CPM.SYS...": correct that MP/M-86 uses `MPM.SYS` generated by GENSYS and loaded by `MPMLDR`, but "LINK86 BDOS.OBJ, XIOS.OBJ TO MPMOS.OBJ" is not documented anywhere I found. GENSYS combines separately built system modules and the XIOS; the kernel modules are not hand-linked into one `MPMOS.OBJ`. [U, flagged as likely wrong]
6. "Run GENSYS ... Specify your compiled XIOS.H86": GENSYS takes the system files by drive (not "XIOS.H86" per se) per the Monarch docs summary. Correct the step after reading the System Guide.
7. "Format target media using HDMAINT or DSKMAINT": not verified for MP/M-86; those belong to later Concurrent/CP/M-86 Plus-era systems. Use image tools plus the OS's own loader writer.
8. "Copy MPMLDR.CMD to the reserved boot sectors" is incorrect/unclear: MP/M-86 uses a customised cold-start/loader on the boot tracks that loads `MPMLDR` (analogous to CP/M-86's `LDCOPY`) rather than copying a `.CMD`; CP/M-86 floppy boot is not a PC-DOS boot sector and has no `55AA` boot signature. [S: comp.os.cpm posts, [U] for details]
9. Missing: target is a *new* XIOS because no IBM PC/PC1640 MP/M-86 exists; also floppy images must be 360K/720K for PC1640; HD needs an expansion controller (320h/IRQ5/DMA3).
10. "BNKXIOS" (from the task brief) is an MP/M II (8080, banked memory) concept; I found no BNKXIOS in the 8086 documentation. [U]

## Open questions

- Does the 2001/2022 DRI licence cover MP/M-86 sources and binaries? Read http://www.cpm.z80.de/license.html (cert expired) and the 2022 Sparks statement.
- Obtain the MP/M-86 System Guide (Sept/Oct 1981) text: need exact GENSYS procedure, XIOS entry list, MPMLDR/boot-track layout. Not at Bitsavers. Try CHM, WinWorld, Gaby's manuals page, or OCR the scan of `MPM86_pgmr_Sep81.pdf`.
- Does `mpm862sr.zip` include everything needed to rebuild all system modules (BDOS, RTM, SUP...), and what exact build/instruction files and PL/M-86 version are needed?
- Which Intel PL/M-86 version (2.x vs 3.1) and which assembler (RASM86 vs ASM86) does the MP/M-86 source need? Where can DOS-hosted DRI RASM86/LINK86 (Randy McLaughlin's copies) legitimately be obtained?
- PC1640 hard disk controller type and 86Box configuration for an HDC at 320h/IRQ5 (86Box PC1640 HDC wiring not verified; remainder of `m_amstrad.c` and 20 MB-model docs).
- Does DOSBox-X's `machine=amstrad` model PC1512 vs PC1640 behaviour, and can its BIOS satisfy an XIOS that hooks INT 13h, INT 08h, etc.? Needs an experiment; no documentation found.
- Prebuilt MP/M-86 binaries: do the WinWorld CompuPro 2.1 disk contents allow a reuse strategy (only replace XIOS), and is the 2.1 BDOS compatible with 2.0 sources?
- Check whether any MP/M-86 emulation of CompuPro 8-16/Altos exists as a stepping stone (none found).
