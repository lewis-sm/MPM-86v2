# PC1640 hardware notes for the MP/M-86 XIOS

Status key: [V] verified against the cited source this session; [U] unverified (from memory or inference; check before relying on it).

## 1. Hard disk

- 86Box machine entry: `[8086] Amstrad PC1640`, internal name `pc1640`, 8086, RAM fixed at 640 KB (min = max = step = 640), flags VIDEO|KEYBOARD|MOUSE, internal video `vid_1640_device` [V]. Source: 86Box `src/machine/machine_table.c`.
- 86Box `machine_pc1640_init` / `machine_amstrad_init` add no hard disk controller and no HDC reference; only the XT FDC (`fdc_xt_device`) [V]. Source: 86Box `src/machine/m_amstrad.c`. So the HD must be attached by adding a controller card in 86Box's storage settings (config key `hdc`).
- Real PC1640 HD20 model: the manual says the disk ships preinstalled and uses HDFORMAT/FDISC/FORMAT (manualslib, Amstrad PC1640 manual p.18) [V]. The controller type on the real machine is not confirmed [U]. MAME models `pc1640hd20` (20 MB) and `pc1640hd30`, with a Seagate ST-225 template of 615 cyl / 4 heads / 17 spt / 512 B (wiki.mamedev.org Driver:pc1640) [V].
- 86Box XT ST-506 controller options (all: I/O 0x320, IRQ 5, DMA 3, BIOS C800h, 512 B sectors, MFM 17 spt) [V]; source `src/disk/hdc_st506_xt.c`. Candidates: `st506_xt` (IBM/Xebec), `st506_xt_gen` (WDXT-GEN), `st506_xt_wd1002a_wx1` (WD1002A-WX1, base 320h/324h, IRQ 2/5, BIOS C800h or none).
- Drive-type switch table includes 615/4/17 (Seagate ST-225, "type 2") = 20 MB for the 20 MB-era boards [V] (same file header). 615*4*17*512 = 21,411,840 bytes (about 20.4 MB) (arithmetic).
- INT 13h geometry for the standard 20 MB drive: 615 cylinders, 4 heads, 17 sectors/track, 512 B/sector [V for 86Box type 2 and MAME template; real PC1640 [U]].
- XT-IDE at 320h: not a PC1640 option in 86Box docs found; no source supports it. Not used.
- 86Box config (`86box.cfg`, from `src/config.c` key names [V]):
  - `[Storage controllers]` `hdc = st506_xt_wd1002a_wx1` (key `hdc` [V]; value name from the `internal_name` table [V]).
  - `[Hard disks]` `hdd_01_parameters = <spt>, <hpc>, <tracks>, <wp>, <bus>`, parsed in that order (spt first) [V]; so `17, 4, 615, 0, mfm`. `hdd_01_mfm_channel = 0` and `hdd_01_fn = <path>` [V keys].
- Image formats [V] (86Box docs, Disk images): raw (.img/.hdd/.ima), .hdi (Japanese), .hdx, .vhd (fixed/dynamic/differencing). For existing images CHS is estimated from file size or header. For raw images, geometry is not stored; the parameters line must be right. Use a raw fixed image of exactly 615*4*17*512 bytes; a fixed VHD or HDX also carries geometry [U for exact VHD geometry].

## 2. Floppy

- PC1640 uses 86Box's XT FDC (`fdc_xt_device`) [V]. Keys `fdd_01_type`, `fdd_01_fn`, `fdd_01_writeprot` exist [V]; type value strings (e.g. `525_2dd`, `35_2dd`) are from memory [U].
- Formats: 86Box accepts raw .img/.ima/.dsk/.flp/.vfd/.xdf, 86F, IMD, TD0 etc. Geometry is detected from the image header, then a DOS BPB, then file size. For a non-DOS disk (our CP/M-86 format), set `fdd_01_check_bpb = 0` and do not truncate the image [V] (86Box docs, Disk images). Capacity choice (360K/720K) is by drive type and image size [U].
- Boot: standard ROM BIOS loads track 0 sector 1 to 0000:7C00 and jumps to it [U, IBM PC BIOS convention]. DRI's own Concurrent CP/M boot sector instead reads via `int 13h` AH=02 and loads a track into a segment (`loader/boot.a86`) [V].
- Boot order: PC1640 BIOS tries floppy A: first, then hard disk [U]. 86Box has no boot-order setting for this machine [U].

## 3. Timer, PIC, console

- Concurrent CP/M-86 PC XIOS: tick vector INT 08h (`tick_int equ 08h`), PIC at 20h/21h with non-specific EOI 20h, 8253 at 40h-43h, command port 43h, channel 0; its constant `timer_60_hz equ 19886` gives 60.001 Hz [V]; source `xios/xios.a86`, ccpm8620.zip.
- 50 Hz: 1193182 / 50 = 23864 (arithmetic; 0x5D38). Reload value for channel 0, mode 2 or 3, lo/hi bytes [U for mode choice].
- Chaining to the BIOS INT 8 handler every Nth tick (to keep the BIOS clock/motor timeout sane): standard practice [U]. If the XIOS uses the BIOS for floppy I/O, the BIOS motor-off counter in the BIOS data area needs INT 8 to run; at 50 Hz call the old handler about every 2.75 ticks or accept drift [U].
- INT 10h/INT 16h: documented IBM BIOS services [U]. PC1640 video is EGA/CGA combined (`ega_init` + `cga_init`, ports 3A0h-3DFh, ROM 40100 at C0000h, 32 KB) with mode switch via port 3DBh [V] (`m_amstrad.c`). The PC1640 BIOS keyboard uses `scancode_pc200` [V]; the keyboard goes through the BIOS INT 9/16h [U]. INT 10h AH=0Eh teletype is safe in text mode 3 [U]. The PC1512 differs (CGA only), which matters little for BIOS calls [U].
- Reentrancy: the BIOS is not reentrant, so serialise all INT 10h/13h/16h calls with a gate [U; matches project decision].

## 4. Source availability

- Concurrent CP/M-86 2.0 for the IBM PC source: `http://www.cpm.z80.de/download/ccpm8620.zip` (downloaded and inspected; the server certificate had expired, so fetched with `curl -k`) [V]. Also a 3.1 source at `ccpmv31.zip` (Restless Systems CP/M-86 Timeline) [V, not inspected]. Contains `xios/xios.a86` (117 KB, "Concurrent CP/M-86 eXtended I/O System for the IBM Personal Computer, Copyright 1983 DRI") and `loader/boot.a86`. The zip is a DRI source-listing account, with PLM86 and serialisation directories excluded.
- Licence: the XIOS header states "Permission is hereby granted to use or abstract the following program in the implementation of Concurrent CP/M-86, CP/M, MP/M or CP/Net for the 8086 or 8088" [V]. This is a specific grant for MP/M, which covers our use. General licence on cpm.z80.de: a 2022 e-mail from Bryan Sparks (DRDOS, Inc.) grants "a right to use, distribute, modify, enhance, and otherwise make available in a nonexclusive manner CP/M and its derivatives" [V] (cpm.z80.de/license.html). The older 2001 Caldera grant was tied to the Unofficial CP/M Web Site. No formal licence text or OSI licence, so redistribution remains the owner's decision.
- Reusable hardware code in `xios.a86` [V by grep, code not fully read]: 8259 PIC and 8253 timer equates and tick ISR; console/video; the floppy driver is a direct 8272 FDC plus 8237 DMA driver (ports 3F2h/3F4h/3F5h), not INT 13h. The XIOS does not call INT 10h/13h/16h (grep found none) [V]. Our plan (BIOS INT 13h/10h/16h) therefore means writing those parts new; only the tick ISR, PIC/timer init, dispatch structure and XIOS tables are reusable. A direct-hardware floppy driver could be reused instead, but the PC1640 FDC/DMA must be verified in 86Box [U]. `boot.a86` is a useful model for an INT 13h boot sector [V].
- Amstrad-specific XIOS: seasip.info documents a DOS Plus/PC1512 XIOS (checks for PC1512, Olivetti, Compaq, AT); it installs its own INT 13h handler [V]. No licence or source link confirmed [U].

## 5. Memory map

- RAM fixed at 640 KB in 86Box PC1640 [V], so conventional memory is 00000h-9FFFFh (A0000h). Video RAM region A0000h-BFFFFh [U, PC standard]; EGA ROM at C0000h (32 KB) [V]; fixed-disk controller BIOS at C8000h if enabled [V]; system BIOS at FC000h (two interleaved 16 KB ROMs 40044.v3/40043.v3 at 0xFC000, size 16384) [V]. Full F0000-FFFFF layout [U].
- Interrupt vectors 0000h-03FFh; BIOS data area 0400h-04FFh (0040:0000); DOS/BASIC area 0500h on [U, IBM PC convention]. The XIOS must not use 0000-04FFh, and if it hooks INT 8 it should save the old vector.
- Safe GENSYS placement: OS at paragraph 1008 (address 10080h) is above the BIOS area, and one partition below A000h paragraph is consistent with 640 KB [V on RAM, U on layout]. Also check the boot/load area 0000:7C00 is above 0500h but below the OS; the sector load address 7C00h lies in the 0000:xxxx region below paragraph 1008, so it is not overwritten by MPM.SYS [arithmetic, 7C00h < 10080h].

## Gaps

- Real PC1640 HD controller identity and its INT 13h behaviour (ROM-based).
- 86Box floppy type strings, boot order behaviour, whether PC1640 BIOS honours an HD without option ROM (WD1002A-WX1 with BIOS at C800h needed).
- Original Amstrad technical manual specifications page not retrieved.
- XIOS source not read in full.
