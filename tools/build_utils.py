#!/usr/bin/env python3
"""Build the MP/M-86 2.0 utilities from the DRI sources (vendor/dri-src/x/06..11).

Uses the Intel DOS tools under emu2 in the Docker image (see tools/cpm86.py): PLM86 (V2.7 from
vendor/plm86-27 by default, or the V3.1 in vendor/cpm86-crossdev/src/inteltools), ASM86, LINK86,
LOC86, OH86, then DRI's GENCMD.  The recipe follows DRI's VAX scripts (07/MPMCMD.CPM,
08/SMPMCMD.CPM, ...), with the VAX steps replaced by local ones.

Usage: build_utils.py [--plm 27|31] [--out build/utils20] [names...]
Outputs NAME.CMD files in the output directory and a build.log.
"""
import argparse, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cpm86

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = os.path.join(ROOT, "vendor")
SRC = os.path.join(V, "dri-src", "x")
INTEL = os.path.join(V, "cpm86-crossdev", "src", "inteltools")
DRTOOLS = os.path.join(V, "cpm86-crossdev", "src", "drtools")

# Mixed code+data model utilities (disk 07): source name -> CMD name
MIXED = {"abort": "abort", "attach": "attach", "cons": "console", "dir": "dir", "dskrst": "dskreset",
         "era": "era", "eraq": "eraq", "ren": "ren", "set": "set", "show": "show", "spool": "spool",
         "sspool": "stopsplr", "tod": "tod", "type": "type"}

# Separate code/data model (disks 08, 09): name -> (PLM modules, startup obj, gencmd data[] max, output CMD)
# The data[] "x" (max memory) values are DRI's (08/GENSEP.SUB); "b" and "m" come from the LOC86 map.
SEPARATE = {
    "pip": (["pip"], "scd", "x980", "pip"),
    "ed": (["ed"], "scd", "xfff", "ed"),
    "gencmd": (["gencmd"], "scd", "xff0", "gencmd"),
    "gendef": (["gendef", "gtoken", "gscan", "gemit"], "scd", "", "gendef"),
    "stat86": (["stat86", "dpb86"], "scd", "xfff", "stat"),
}
# Programs the V2.7 compiler cannot build (ED: "LIMIT EXCEEDED: PROGRAM COMPLEXITY") use V3.1
PLM31_ONLY = {"ed"}
# "m" values from 08/GENSEP.SUB (DRI hand-picked); ours is used when larger
DRI_M = {"pip": 0x374, "ed": 0x253, "gencmd": 0x2b0, "stat86": 0x352, "sdir86": 0x3c5}
LOC_SEP = "od(sm(code,dats,data,stack,const)) ad(sm(code(0))) ss(stack(+32))"
LOC_MIXED = "od(sm(dats,code,data,stack,const)) ad(sm(dats(0),code(0))) ss(stack(+32))"


def plm_files(which):
    """(PLM86.EXE, PLM86.LIB) for the chosen compiler."""
    if which == "27":
        exe = os.path.join(V, "plm86-27", "zip", "PLM86.EXE")
        lib = os.path.join(V, "plm86-27", "img", "PLM86.LIB")
        if not (os.path.exists(exe) and os.path.exists(lib)):
            sys.exit("PL/M-86 V2.7 not extracted: see docs/NEXT.md (vendor/plm86-27/zip/PLM86.EXE, img/PLM86.LIB)")
        return exe, lib
    return os.path.join(INTEL, "plm86.exe"), os.path.join(INTEL, "plm86.lib")


# Changes to the staged copy of a DRI source (vendor/ is left as downloaded): file -> (pattern, replacement, count).
# Each change has a number (D1, D2, ...), marked in comments in the changed source and described in
# docs/divergences.md; tools/check.py fails if a number is missing there.
def marked(number, where, why, code):
    """CODE between comments that say it is ours, and where the DRI source it replaces is."""
    lines = ["", "/* MPM86-REBUILD CHANGE %s (docs/divergences.md), not DRI's code." % number,
             "   Original: MP/M-86 2.0 source, %s" % where] + ["   " + w for w in why] + ["*/"]
    return "\r\n".join(lines + code + ["/* END OF CHANGE %s */" % number])


SOURCE_FIXES = {
    "pip.plm": [
        # D1: a wildcard copy started 16K into every file bigger than that (ticket 31)
        (r"(CALL MOVE\(\.odest\.fcb\(1\),\.SOURCE\.FCB\(1\),15\);[^\r\n]*)",
         "\\1" + marked("D1", "disk 08, PIP.PLM, MULTCOPY, line 1593",
                        ["The move above takes the extent number from the directory search. DRI",
                         "reset it for the destination only; the source must start at extent 0."],
                        ["        source.fcb(12) = 0;"]), 1),
        # D2: PL/M-86 does not say which operand is evaluated first, and ours takes the right one
        (r"RETURN SHL\(RDHEX,4\) OR RDHEX;",
         marked("D2", "disk 08, PIP.PLM, line 1241: RETURN SHL(RDHEX,4) OR RDHEX;",
                ["The first digit must be read first."],
                ["        DECLARE H BYTE;", "        H = RDHEX;", "        RETURN SHL(H,4) OR RDHEX;"]), 1),
    ],
    "gencmd.plm": [    # D3: the same order of evaluation, for hex digits and for pairs of bytes
        (r"RETURN SHL\(READHEX,4\) OR READHEX;",
         marked("D3", "disk 08, GENCMD.PLM, line 458: RETURN SHL(READHEX,4) OR READHEX;",
                ["The first digit must be read first."],
                ["        DECLARE H BYTE;", "        H = READHEX;", "        RETURN SHL(H,4) OR READHEX;"]), 1),
        (r"make\$double\(readcs,\s*readcs\)", "readaddr /* CHANGE D3 */", 3),
        (r"(END READCS;)",
         "\\1" + marked("D3", "disk 08, GENCMD.PLM, lines 471, 533, 612: MAKE$DOUBLE(READCS,READCS)",
                        ["Those three calls use READADDR, which reads the two bytes in order."],
                        ["    READADDR: PROCEDURE ADDRESS;", "        DECLARE H BYTE;", "        H = READCS;",
                         "        RETURN MAKE$DOUBLE(H, READCS);", "        END READADDR;"]), 1),
    ],
}
# D4, D5: the date code of TOD, SHOW and SDIR's TIMEST (the same text, copied three times) is made to work
# after 1999 (ticket 16). The year is kept as years since 1900, 78 to 177, as DRI's code did up to 99.
_DATE_FIXES = {
    "tod.plm": 1, "show.plm": 1, "timest.plm": 0,      # files that read a date: 1, files that only show one: 0
}
for _name, _reads in _DATE_FIXES.items():
    _where = {"tod.plm": "disk 07, TOD.PLM, ", "show.plm": "disk 07, SHOW.PLM, ",
              "timest.plm": "disk 09, TIMEST.PLM, "}[_name]
    SOURCE_FIXES[_name] = [
        (r"call emit\$bin\$pair\(year\);",
         marked("D5", _where + "EMIT$DATE$TIME: call emit$bin$pair(year);",
                ["The year is 78 to 177 (years since 1900); the two digits shown are the last two."],
                ["    call emit$bin$pair(year mod 100);"]), 1)]
    if _reads:
        SOURCE_FIXES[_name].append(
            (r"year  = scan\$delimiter\('/',base\$year,99\);",
             marked("D4", _where + "SET$DATE$TIME: year = scan$delimiter('/',base$year,99);",
                    ["DRI accepted the years 78 to 99 only. Two digits 00 to 77 now mean 2000 to 2077."],
                    ["    year = scan$delimiter('/',0,99);",
                     "    if year < base$year then year = year + 100;"]), 1))


def fix_sources(work):
    for name, fixes in SOURCE_FIXES.items():
        path = os.path.join(work, name)
        if not os.path.exists(path):
            continue
        text = open(path, "rb").read().decode("latin1")
        for pattern, new, count in fixes:
            text, n = re.subn(pattern, new, text, flags=re.I)
            if n != count:
                sys.exit("%s: expected %d of %r, found %d" % (name, count, pattern, n))
        open(path, "wb").write(text.encode("latin1"))


def stage(work, which, disks):
    os.makedirs(work, exist_ok=True)
    for d in disks:
        for f in os.listdir(os.path.join(SRC, d)):
            if f.upper().endswith((".PLM", ".LIT", ".A86", ".PLB", ".DAT", ".ASM", ".EXT", ".X86", ".TEX")):
                cpm86.crlf(os.path.join(SRC, d, f), os.path.join(work, f.lower()))
    # Some files in the DRI archive are 128-byte VAX error stubs ("%TYPE-W, error opening ..."):
    # the original copy was never saved.  Where disk 07 has a real file of that name, use it.
    for f in os.listdir(work):
        p = os.path.join(work, f)
        if os.path.getsize(p) <= 256 and open(p, "rb").read(7) == b"%TYPE-W":
            alt = os.path.join(SRC, "07", f.upper())
            if os.path.exists(alt) and open(alt, "rb").read(7) != b"%TYPE-W":
                cpm86.crlf(alt, p)
                print(f"  note: {f} is a stub on this disk; using disk 07's copy")
    fix_sources(work)
    exe, lib = plm_files(which)
    shutil.copyfile(exe, os.path.join(work, "plm86.exe"))
    shutil.copyfile(os.path.join(INTEL, "plm86.exe"), os.path.join(work, "plm31.exe"))
    shutil.copyfile(lib, os.path.join(work, "plm86.lib"))
    for f in ("asm86.exe", "link86.exe", "loc86.exe", "oh86.exe"):
        shutil.copyfile(os.path.join(INTEL, f), os.path.join(work, f))
    shutil.copyfile(os.path.join(DRTOOLS, "gencmd.cmd"), os.path.join(work, "dr_gencmd.cmd"))


def mixed_steps(names):
    s = ["export EMU2_DRIVE_D=/work", "emu2 asm86.exe mcd.a86 > asm_mcd.log 2>&1"]
    for n in names:
        out = MIXED[n]
        s += [f"echo '== {n}'",
              f"emu2 plm86.exe {n}.plm 'optimize(3)' debug > {n}.plog 2>&1",
              f"emu2 link86.exe mcd.obj,{n}.obj to {n}.lnk > {n}.llog 2>&1",
              f"emu2 loc86.exe {n}.lnk '{LOC_MIXED}' > {n}.clog 2>&1",
              f"emu2 oh86.exe {n} > {n}.hlog 2>&1",
              f"mv {n}.hex {out}.h86",
              f"emu2 dr_gencmd.cmd {out} > {n}.glog 2>&1"]
    return s


def sep_steps(name):
    mods, startup, _, out = SEPARATE[name]
    s = [f"echo '== {name}'"]
    for m in mods:
        s.append(f"emu2 {'plm31' if name in PLM31_ONLY else 'plm86'}.exe {m}.plm 'optimize(3)' debug > {m}.plog 2>&1")
    objs = ",".join([startup + ".obj"] + [m + ".obj" for m in mods])
    s += [f"emu2 link86.exe {objs} to {name}.lnk > {name}.llog 2>&1",
          f"emu2 loc86.exe {name}.lnk '{LOC_SEP}' > {name}.clog 2>&1",
          f"emu2 oh86.exe {name} > {name}.hlog 2>&1",
          f"mv {name}.hex {out}.h86"]
    return s


def segmap(path):
    """{segment name: (start, stop, length)} from the SEGMENT MAP of a LOC86 .mp2 file"""
    txt = open(path, errors="replace").read().replace("\r", "")
    sec = txt.split("SEGMENT MAP")[1].split("GROUP MAP")[0]
    segs = {}
    for l in sec.split("\n"):
        m = re.match(r"\s*([0-9A-F]{5})H\s+([0-9A-F]{5})H\s+(?:\w\s+)?([0-9A-F]{4})H\s+\w\s+(\w+)", l)
        if m:
            segs[m.group(4)] = (int(m.group(1), 16), int(m.group(2), 16), int(m.group(3), 16))
    return segs


def report(work, label, plms, cmd, extra=""):
    """Check the PL/M logs of one program and print a line; True when built without errors."""
    errs, seen = 0, False
    for m in plms:
        p = os.path.join(work, m + ".plog")
        txt = open(p, errors="replace").read() if os.path.exists(p) else ""
        r = re.search(r"(\d+) WARNINGS?,\s+(\d+) ERRORS?", txt)
        seen |= bool(r)
        errs += int(r.group(2)) if r else 1
    path = os.path.join(work, cmd + ".cmd")
    built = os.path.exists(path)
    size = "%6d bytes" % os.path.getsize(path) if built else "NOT BUILT"
    print(f"  {label:14} {size:>12}  plm86 errors: {errs}{'  ' + extra if extra else ''}")
    return built and seen and errs == 0


def gencmd_args(work, name):
    """gencmd data[...] option for a separate-model program, from its LOC86 map.

    b = paragraph where the data group starts in the hex file (end of CODE, rounded up),
    m = minimum memory for the data group in paragraphs, x = DRI's maximum (08/GENSEP.SUB)."""
    segs = segmap(os.path.join(work, name + ".mp2"))
    code_end = segs["CODE"][1] + 1
    b = -(-code_end // 16)
    first = min(a[0] for k, a in segs.items() if k != "CODE")
    last = max(a[1] for k, a in segs.items() if k != "CODE") + 1
    m = -(-(last - first) // 16)
    m = max(m, DRI_M.get(name, 0))      # DRI's minimum (they leave room for buffers)
    x = SEPARATE[name][2] if name in SEPARATE else "xfff"
    if name == "gendef":                # DRI gave GENDEF only the base
        return f"data[b{b:x}]"
    return f"data[b{b:x} m{m:x}{' ' + x if x else ''}]"


# Disk 09 programs: SDIR (separate model, many modules) and MPMSTAT (command + resident process)
D09 = ["sdir", "mpmstat", "mpmstat.rsp"]
SDIR_MODS = ["main86", "scan", "search", "sort", "disp", "dpb86", "util", "timest"]
LOC_SDIR = "od(sm(code,dats,data,const,stack)) ad(sm(code(0))) ss(stack(+32))"


def d09_steps(names):
    s = ["export EMU2_DRIVE_D=/work", "emu2 asm86.exe scd.a86 > asm_scd.log 2>&1",
         "emu2 asm86.exe mcd.a86 > asm_mcd.log 2>&1", "emu2 asm86.exe rspasm.a86 > asm_rsp.log 2>&1"]
    if "sdir" in names:
        for m in SDIR_MODS:
            s.append(f"emu2 plm86.exe {m}.plm 'optimize(3)' debug > {m}.plog 2>&1")
        s += ["emu2 link86.exe scd.obj," + ",".join(m + ".obj" for m in SDIR_MODS) + " to sdir86.lnk > sdir86.llog 2>&1",
              f"emu2 loc86.exe sdir86.lnk '{LOC_SDIR}' > sdir86.clog 2>&1",
              "emu2 oh86.exe sdir86 > sdir86.hlog 2>&1", "mv sdir86.hex sdir.h86"]
    if "mpmstat" in names:    # the command: mixed model like the disk 07 utilities
        s += ["emu2 plm86.exe stscmd.plm 'optimize(3)' debug > stscmd.plog 2>&1",
              "emu2 link86.exe mcd.obj,stscmd.obj to stscmd.lnk > stscmd.llog 2>&1",
              f"emu2 loc86.exe stscmd.lnk '{LOC_MIXED}' > stscmd.clog 2>&1",
              "emu2 oh86.exe stscmd > stscmd.hlog 2>&1", "mv stscmd.hex stscmd.h86"]
    if "mpmstat.rsp" in names:
        s += ["emu2 plm86.exe stsrsp.plm 'optimize(3)' debug > stsrsp.plog 2>&1",
              "emu2 link86.exe rspasm.obj,stsrsp.obj to stsrsp.lnk > stsrsp.llog 2>&1",
              "emu2 loc86.exe stsrsp.lnk 'od(sm(dats,code,data,const)) ad(sm(dats(0),code(0))) ss(stack(0))' > stsrsp.clog 2>&1",
              "emu2 oh86.exe stsrsp > stsrsp.hlog 2>&1", "mv stsrsp.hex stsrsp.h86"]
    return s


def build_d09(a, names):
    """Returns (ok, log)."""
    work = os.path.join(a.out, "d09")
    shutil.rmtree(work, ignore_errors=True)
    stage(work, a.plm, ["09"])
    log = cpm86.run(work, d09_steps(names))
    # GENCMD in clean directories (see main)
    jobs = []       # (h86 base, gencmd args, result file name)
    if "sdir" in names and os.path.exists(os.path.join(work, "sdir86.mp2")):
        jobs.append(("sdir", f"'{gencmd_args(work, 'sdir86')}'", "sdir.cmd"))
    if "mpmstat" in names:
        jobs.append(("stscmd", "", "mpmstat.cmd"))
    if "mpmstat.rsp" in names:
        jobs.append(("stsrsp", "", "mpmstat.rsp"))
    steps = ["export EMU2_DRIVE_D=/work"]
    for base, args, res in jobs:
        if os.path.exists(os.path.join(work, base + ".h86")):
            steps += [f"mkdir -p gen/{base}", f"cp dr_gencmd.cmd {base}.h86 gen/{base}/",
                      f"(cd gen/{base} && emu2 dr_gencmd.cmd {base} {args} > ../../{base}.glog 2>&1)",
                      f"cp gen/{base}/{base}.cmd {res}"]
    if len(steps) > 1:
        log += cpm86.run(work, steps)
    ok = True
    for base, args, res in jobs:
        plms = SDIR_MODS if base == "sdir" else [base]
        txt = res.split(".")[0] + "." + res.split(".")[1]
        path = os.path.join(work, res)
        built = os.path.exists(path)
        errs = 0
        for m in plms:
            p = os.path.join(work, m + ".plog")
            t = open(p, errors="replace").read() if os.path.exists(p) else ""
            r = re.search(r"(\d+) WARNINGS?,\s+(\d+) ERRORS?", t)
            errs += int(r.group(2)) if r else 1
        print(f"  {res.upper():14} {'%6d bytes' % os.path.getsize(path) if built else 'NOT BUILT':>12}  plm86 errors: {errs}  {args.strip(chr(39))}")
        ok &= built and errs == 0
        if built:
            shutil.copyfile(path, os.path.join(a.out, res))
    return ok, log


def tidy(work):
    """The sources on disks 06, 10 and 11 as PL/M-86 V2.7 accepts them: nothing after the CP/M end-of-file mark
    (its padding makes the last line too long), no $date control, and include files named without the ISIS drive
    :F1: (they are all in the one directory here)."""
    for f in os.listdir(work):
        if f.endswith((".plm", ".lit", ".ext", ".x86", ".tex", ".dat", ".a86", ".asm")):
            p = os.path.join(work, f)
            data = open(p, "rb").read().split(b"\x1a")[0].rstrip(b"\r\n") + b"\r\n"
            data = re.sub(rb"(?im)^\$date\(.*$", b"", data)
            open(p, "wb").write(re.sub(rb"(?i):f1:", b"", data))


# DDT86 (disk 06, DRI's DDT86.SUB): the assembler and disassembler are PL/M-86, the debugger itself is ASM86;
# the three hex files are joined with PIP.  The opcode tables DRI made with a PL/I program are on the disk.
LOC_DDT = "ad(sm(dats(0),code(0h))) od(sm(dats,code,const,data))"


def build_ddt86(a):
    """Returns (ok, log)."""
    work = os.path.join(a.out, "d06")
    shutil.rmtree(work, ignore_errors=True)
    stage(work, a.plm, ["06"])
    tidy(work)
    for f in ("asm86.cmd", "pip.cmd"):
        shutil.copyfile(os.path.join(DRTOOLS, f), os.path.join(work, "dr_" + f))
    mods = ["ins86", "dis86", "ass86", "asmtab"]
    steps = ["export EMU2_DRIVE_D=/work"]
    steps += [f"emu2 plm86.exe {m}.plm debug > {m}.plog 2>&1" for m in mods]
    for base, objs in (("dis86", "dislnk86.obj,dis86.obj,ins86.obj,plm86.lib"),
                       ("ass86", "asslnk86.obj,asmtab.obj,ass86.obj,'po(dis86.abs)',plm86.lib")):
        start = base[:3] + "lnk86"
        steps += [f"emu2 asm86.exe {start}.asm debug > {start}.alog 2>&1",
                  f"emu2 link86.exe {objs} to {base}.lnk > {base}.llog 2>&1",
                  f"emu2 loc86.exe {base}.lnk to {base}.abs '{LOC_DDT}' > {base}.clog 2>&1",
                  f"emu2 oh86.exe {base}.abs to {base}.h86 > {base}.hlog 2>&1"]
    steps += ["emu2 dr_asm86.cmd ddt86 '$fi' > ddt86.alog 2>&1",
              "emu2 dr_pip.cmd ddt86.h86=ddt86.h86,dis86.h86,ass86.h86 > ddt86.pip 2>&1",
              "mkdir -p gen/ddt86", "cp dr_gencmd.cmd ddt86.h86 gen/ddt86/",
              "(cd gen/ddt86 && emu2 dr_gencmd.cmd ddt86 8080 'code[m366]' > ../../ddt86.glog 2>&1)",
              "cp gen/ddt86/ddt86.cmd ddt86.cmd"]
    log = cpm86.run(work, steps)
    ok = report(work, "DDT86.CMD", mods, "ddt86")
    if os.path.exists(os.path.join(work, "ddt86.cmd")):
        built = open(os.path.join(work, "ddt86.cmd"), "rb").read()
        shipped = open(os.path.join(SRC, "06", "DDT86.CMD"), "rb").read()
        diff = sum(x != y for x, y in zip(built, shipped))
        print("    against DRI's shipped DDT86.CMD: " + ("identical" if built == shipped else
              "%d vs %d bytes, %d differing" % (len(built), len(shipped), diff)))
        shutil.copyfile(os.path.join(work, "ddt86.cmd"), os.path.join(a.out, "ddt86.cmd"))
    return ok, log


# ASM86 (disks 10 and 11, DRI's 11/ASM86ALL.CPM): 31 PL/M-86 modules, linked in groups
ASM_GROUPS = [["cmac1", "cmac2", "cmac3", "cmac4", "cmac5"], ["mnem1", "mnem2", "mnem3", "mnem4", "symb"],
              ["io", "subr1", "subr2", "files", "scan"], ["print", "predef", "ermod", "text", "outp"],
              ["expr", "brexpr", "pseud1", "pseud2", "cmsubr"], ["instr", "dline", "global", "cm", "cm2"]]


def build_asm86(a):
    """Returns (ok, log)."""
    work = os.path.join(a.out, "asm")
    shutil.rmtree(work, ignore_errors=True)
    stage(work, a.plm, ["10", "11"])
    tidy(work)
    mods = ["mainp"] + [m for g in ASM_GROUPS for m in g]
    steps = ["export EMU2_DRIVE_D=/work"]
    steps += [f"emu2 plm86.exe {m}.plm 'optimize(2)' debug > {m}.plog 2>&1" for m in mods]
    steps.append("emu2 asm86.exe c86lnk.asm debug > c86lnk.alog 2>&1")
    for i, g in enumerate(ASM_GROUPS):
        steps.append(f"emu2 link86.exe {','.join(m + '.obj' for m in g)} to f1{i + 1}.mod > f1{i + 1}.llog 2>&1")
    steps += ["emu2 link86.exe f11.mod,f12.mod,f13.mod to f21.mod > f21.llog 2>&1",
              "emu2 link86.exe f14.mod,f15.mod,f16.mod to f22.mod > f22.llog 2>&1",
              "emu2 link86.exe c86lnk.obj,mainp.obj,f21.mod,f22.mod,plm86.lib to asm86.lnk > asm86.llog 2>&1",
              "emu2 loc86.exe asm86.lnk nopublics 'ad(sm(code(0))) od(sm(code,const,stack))' > asm86.clog 2>&1",
              "emu2 oh86.exe asm86 > asm86.hlog 2>&1", "mv asm86.hex asm86.h86"]
    log = cpm86.run(work, steps)
    args = ""
    if os.path.exists(os.path.join(work, "asm86.mp2")):
        segs = segmap(os.path.join(work, "asm86.mp2"))
        base = segs["CONST"][0] // 16
        minimum = -(-(segs["MEMORY"][0] - segs["CONST"][0]) // 16) + 0x100     # + 4K for the symbol table
        args = f"data[b{base:x} m{minimum:x} xfff]"
        log += cpm86.run(work, ["mkdir -p gen/asm86", "cp dr_gencmd.cmd asm86.h86 gen/asm86/",
                                f"(cd gen/asm86 && emu2 dr_gencmd.cmd asm86 '{args}' > ../../asm86.glog 2>&1)",
                                "cp gen/asm86/asm86.cmd asm86.cmd"])
    ok = report(work, "ASM86.CMD", mods, "asm86", args)
    if os.path.exists(os.path.join(work, "asm86.cmd")):
        shutil.copyfile(os.path.join(work, "asm86.cmd"), os.path.join(a.out, "asm86.cmd"))
    return ok, log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plm", default="27", choices=["27", "31"])
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "utils20"))
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    own = {"ddt86": build_ddt86, "asm86": build_asm86}      # disks with a recipe of their own
    names = a.names or list(MIXED) + list(SEPARATE) + D09 + list(own)
    bad = [n for n in names if n not in MIXED and n not in SEPARATE and n not in D09 and n not in own]
    if bad:
        sys.exit("unknown utility: %s (known: %s)" % (bad, list(MIXED) + list(SEPARATE) + D09 + list(own)))
    ok = True
    log = ""
    old = os.path.join(a.out, "sspool.cmd")      # STOPSPLR's name in earlier builds
    if os.path.exists(old):
        os.remove(old)

    mix = [n for n in names if n in MIXED]
    if mix:
        work = os.path.join(a.out, "mix")
        shutil.rmtree(work, ignore_errors=True)
        stage(work, a.plm, ["07"])
        log += cpm86.run(work, mixed_steps(mix))
        for n in mix:
            ok &= report(work, MIXED[n].upper() + ".CMD", [n], MIXED[n])
            if os.path.exists(os.path.join(work, MIXED[n] + ".cmd")):
                shutil.copyfile(os.path.join(work, MIXED[n] + ".cmd"), os.path.join(a.out, MIXED[n] + ".cmd"))

    sep = [n for n in names if n in SEPARATE]
    if sep:
        work = os.path.join(a.out, "sep")
        shutil.rmtree(work, ignore_errors=True)
        stage(work, a.plm, ["08"])
        steps = ["export EMU2_DRIVE_D=/work", "emu2 asm86.exe scd.a86 > asm_scd.log 2>&1"]
        for n in sep:
            steps += sep_steps(n)
        log += cpm86.run(work, steps)
        # GENCMD must run in a clean directory: next to the other build files (notably the LOC86
        # output named like the program) it fails with a bogus "CHECK SUM ERROR".
        steps = ["export EMU2_DRIVE_D=/work"]
        args = {}
        for n in sep:
            out = SEPARATE[n][3]
            if os.path.exists(os.path.join(work, n + ".mp2")) and os.path.exists(os.path.join(work, out + ".h86")):
                args[n] = gencmd_args(work, n)
                steps += [f"mkdir -p gen/{out}", f"cp dr_gencmd.cmd {out}.h86 gen/{out}/",
                          f"(cd gen/{out} && emu2 dr_gencmd.cmd {out} '{args[n]}' > ../../{n}.glog 2>&1)",
                          f"cp gen/{out}/{out}.cmd {out}.cmd"]
        if len(steps) > 1:
            log += cpm86.run(work, steps)
        for n in sep:
            out = SEPARATE[n][3]
            ok &= report(work, out.upper() + ".CMD", SEPARATE[n][0], out, args.get(n, ""))
            if os.path.exists(os.path.join(work, out + ".cmd")):
                shutil.copyfile(os.path.join(work, out + ".cmd"), os.path.join(a.out, out + ".cmd"))
    d09 = [n for n in names if n in D09]
    if d09:
        good, more = build_d09(a, d09)
        ok &= good
        log += more
    for n in names:
        if n in own:
            good, more = own[n](a)
            ok &= good
            log += more
    open(os.path.join(a.out, "build.log"), "w").write(log)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
