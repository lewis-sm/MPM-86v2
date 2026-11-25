# Licence review of the vendored material (2026-11-25)

Not legal advice. This records what the sources say, what they do not say, and what we can safely do. Sources: files in `vendor/cpm86-crossdev`, the licence pages on cpm.retropc.se, retrotechnology.com, the 86Box roms repo, the cpm86-crossdev README and WinWorld's copyright page (fetched 2026-11-25).

## What is in `vendor/` and where it came from
| Item | Origin | Rights holder | Licence evidence | Status |
|---|---|---|---|---|
| MP/M-86 2.0 source (`dri-src`) | mpm862sr.zip, cpm.z80.de / cpm.retropc.se | Digital Research (now DR-DOS Inc. / Lineo's successor) | Lineo/Caldera email of 19 Oct 2001, see below | Grey: only "as part of the Unofficial CP/M Web Site"; MP/M-86 not named |
| MP/M-86 2.1 binaries, DRI CP/M-86 tools (GENSYS, GENCMD, GENDEF, ...) | mpm86-21.zip, cpm.z80.de; tools via tsupplis/cpm86-crossdev | same | same | same |
| CompuPro MPM 8-16 2.1F disk (`compupro21`) | WinWorld | DRI / CompuPro | none found | Unlicensed, kept for reference only |
| CP/M-86 1.1 disk (`cpm86-11.td0`) | supplied by the project owner | DRI | the owner's copy | Not to be published |
| Intel PL/M-86 V2.7 (`plm86-27`) | WinWorld download | Intel | none; WinWorld says copyright stays with the publisher | Proprietary, no grant |
| Intel PL/M-86 V3.1, ASM86, LINK86, LOC86, OH86, LIB86 (`cpm86-crossdev/src/inteltools`) | tsupplis/cpm86-crossdev (from retroarchive.org PLM8086Tools.zip) | Intel | that repo marks PL/M-86 "Unclear" | Proprietary, no grant |
| emu2-cpm86, Docker image | github (GPL-2.0) | its authors | GPL-2.0 | Fine; we only run it |
| Amstrad PC1640 BIOS ROMs (`86box-roms`) | github.com/86Box/roms | Amstrad (now Sky) | repo LICENSE: "property of their respective copyright owners ... in the interest of preservation"; no grant | Do not redistribute |
| MP/M-86 manuals PDFs (`vendor/docs`), OCR text (`vendor/text`) | bitsavers etc. | DRI | none | Reference only, do not publish |

## The Digital Research grant
- The licence page on cpm.retropc.se says the old Caldera agreement "is no longer valid" and now shows one email from Bryan Sparks (CEO of Lineo), 19 Oct 2001. It grants a "right to use, distribute, modify, enhance and otherwise make available in a nonexclusive manner the CP/M technology as part of the 'Unofficial CP/M Web Site' with its maintainers, developers and community."
- It names "CP/M technology" only. MP/M and MP/M-86 are not named. It does not mention other hosts such as GitHub, and says nothing about attribution.
- The July 2022 statement by Sparks (DR-DOS Inc.), reported by retrotechnology.com and The Register, grants non-exclusive rights to "CP/M and its derivatives" without naming a distributor; the same page says CP/M "is not abandoned software and not in the public domain". The original wording is on gaby.de and was not fetched. Whether "derivatives" covers MP/M-86 is not stated anywhere I found.
- Wikipedia (secondary source, MP/M article) says Caldera permitted "redistribution and modification of all original Digital Research files, including source code, related to the CP/M and MP/M families" through Tim Olmstead's Unofficial CP/M Web Site from 1997, and that Lineo "refreshed and expanded" this on 19 Oct 2001. That points to the MP/M family being in scope of the original Caldera licence, which we did not read in its original wording (the retropc.se page says the Caldera text is no longer valid). It also keeps the same limit: distribution "through" the Unofficial CP/M Web Site.
- Conclusion: the DRI material may be used and modified by us (the grant says "use" and "modify"), but redistributing it from our own repository is not clearly allowed.

## The 2022 clarification (read verbatim 2026-11-25, http://www.gaby.de/cpm/license.html, "Updated 9 July 2022")
In an email thread of 6-7 July 2022 Scott Chapman asked Bryan Sparks (President of DRDOS, Inc.) whether the 2001 "as part of the Unofficial CP/M Web Site" clause meant CP/M could only be distributed from that site. Sparks answered that this "wasn't my intent", and proposed this wording: "Let this paragraph represent a right to use, distribute, modify, enhance, and otherwise make available in a nonexclusive manner CP/M and its derivatives. This right comes from the company, DRDOS, Inc.'s purchase of Digital Research, the company and all assets, dating back to the mid-1990's. DRDOS, Inc. and I, Bryan Sparks, President of DRDOS, Inc. as its representative, is the owner of CP/M and the successor in interest of Digital Research assets."
- The website constraint is removed and the grantor is now DRDOS, Inc. as owner of the Digital Research assets.
- The grant is for "CP/M and its derivatives". MP/M and MP/M-86 are not named; MP/M-86 is arguably a derivative of the CP/M technology (and Wikipedia says the earlier Caldera permission explicitly covered the MP/M family), but the text does not say so.
- It is a short email statement from the owner, not a formal licence: no conditions, no attribution rule, no mention of commercial use. The earlier Caldera terms (below) are the only detailed conditions in circulation.
- This is the strongest evidence so far that redistributing DRI material from our own repository is permitted. A written question to DRDOS, Inc. about MP/M-86 would still settle it.

## The Caldera agreement itself (read 2026-11-25)
Text from the Wayback snapshot of `retroarchive.org/cpm/archive/unofficial/lisence.html` (the Unofficial CP/M site's Caldera licence; cpm.retropc.se says this version is "no longer valid", superseded by the 2001 Lineo email, so treat it as the best evidence of the terms Digital Research's owners had in mind, not as the operative text). Key terms:
- Banner: the DRI software "is NOT public domain, freeware, or shareware. It is still COMMERCIAL software"; free for **personal, non-commercial** use; "you may not sell it. Unless you have obtained permission from Caldera, you may not re-distribute it."
- Part IV (source code): free licence for personal, non-commercial use; commercial products or derivative works need a licence from Caldera before they ship. You may "redistribute the Software for non-commercial purposes, provided any copy must contain all of the original Software's proprietary notices, marks and license terms". You may modify and make derivative works for non-commercial use, "provided that such modifications are provided back to Caldera" (unless Caldera agreed otherwise in writing). You may not remove proprietary notices.
- Part III (binaries): "REDISTRIBUTION OF THE SOFTWARE IS PERMITTED FOR NON-COMMERCIAL PURPOSES" if copyright notices and these terms are duplicated and related materials acknowledge that the software was developed by Caldera; Caldera's name may not be used to endorse derived products.
- Title in the software and all derivative works stays with Caldera; the licence terminates if you break the terms; export controls apply.
- It speaks of "the Software" generally (Caldera CP/M); MP/M-86 is not named in this text.

What this means for us: under these terms a **non-commercial** public repository that keeps every original DRI notice and the licence terms with the DRI-derived files and states Caldera/DRI authorship is the kind of redistribution the text allows, subject to (a) the 2001 Lineo email replacing it, with its "as part of the Unofficial CP/M Web Site" wording, (b) MP/M-86 not being named, (c) derivative works belonging to the rights holder, and (d) the "provide modifications back" clause, which presumably lapsed with Caldera. Commercial use of anything derived (selling images, a paid product) would need a licence. Keep every DRI copyright line in `xios/XIOS.A86` and `xios/LDBIOS.A86` (check they still carry the original DRI notices) if the repo is ever published.

## Intel tools
No Intel licence or statement about its old DOS-era tools was found. The cpm86-crossdev README lists PL/M-86 as "Unclear" and gives no status for ASM86/LINK86/LOC86. WinWorld's copyright page says copyright stays with the original publisher even when software is considered abandoned, and offers no licence. So: proprietary, no permission to redistribute.

## What our repository contains
- Our own work (build scripts, tests, docs, `BOOT.A86`, `tests/CTEST.A86`, tools): ours to license; nothing in it copies the sources above except as noted.
- **`xios/XIOS.A86` and `xios/LDBIOS.A86` are derived from DRI example source that carries its own permission** in the file header: "Copyright (C) 1980, 1981 Digital Research, Inc. ... (Permission is hereby granted to use or abstract the following program in the implementation of CP/M, MP/M or CP/NET for the 8086 or 8088 Microprocessor)". An XIOS for MP/M-86 is exactly that use, so these two files rest on an explicit grant in the code itself, independent of the Caldera/Lineo wording. Both files now keep DRI's copyright line and the full permission text (restored 2026-11-25; an earlier version of our headers only paraphrased it). The same header appears in the other DRI example sources, which we do not copy. They are DRI-derived works. `xios/PC360.LIB.generated` is GENDEF output.
- Docs quote small amounts of DRI documentation (System Guide notes) and Concurrent CP/M-86 XIOS ideas.
- `vendor/` and `build/` are git-ignored, so no DRI binary, Intel tool, ROM or built image is committed. A built floppy image contains DRI kernel modules, so published images would redistribute DRI binaries.

## Recommendations
1. Keep the repository private until the owner decides. The grey area is the DRI-derived XIOS/LDBIOS and any published images.
2. Before going public, either (a) get written confirmation from DR-DOS Inc. (the 2022 grant) that MP/M-86 and a public GitHub repo are covered, or (b) keep DRI-derived files out of the repository and ship only our original code plus a fetch script. For (b) the XIOS would have to be rewritten rather than derived, or distributed as a patch against the DRI example.
3. Never publish built images, ROMs, the Intel tools, the 2.1/CompuPro binaries or the manuals. A `tools/fetch` script that downloads from the original third-party hosts (cpm.z80.de/cpm.retropc.se, WinWorld, 86Box roms) avoids redistribution by us, but the Intel and ROM downloads are still unlicensed copies; document that the user must satisfy themselves about those.
4. DONE 2026-11-25: our own work is under the MIT Licence (`LICENSE`); `NOTICE.md` says that DRI-derived files carry DRI's terms and lists the other third-party material.
5. Open questions to settle with the owner: ask DR-DOS Inc. whether MP/M-86 is covered; check gaby.de/cpm/license.html for the 2022 text; decide whether the project will publish at all.
