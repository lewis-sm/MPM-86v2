#!/usr/bin/env python3
"""Fast repository checks (no 86Box). Run by the pre-commit hook; run it yourself before a commit or push.

  python tools/check.py            static checks, plus the image builds when the sources they depend on changed
  python tools/check.py --build    static checks and the builds, always
  python tools/check.py --full     ... and one image for every test suite (about 2 minutes)
  python tools/check.py --install  point git at .githooks so the pre-commit hook runs this script

Static checks: every tools/*.py compiles; the suites test86.py expects exist in build_pc1640.py (and the
reverse); the A86/DEF sources and docs have no tab-versus-CRLF surprises that the DRI tools reject; every ticket has a
Status, none marked done has an open box, and one marked "except" has; test86.py has no hard-coded build/pc1640 path.
Build checks: build_pc1640.py builds the floppy and HD images (the assemblers, GENDEF, GENSYS and the image
builders all run; an assembler error or a missing "wrote" line fails the check). The 86Box suites are the
slower second line: `python tools/test86.py --build [--hd] --suite <name>`.
Exit status 0 when every check passed (build checks skipped for lack of the toolchain count as a pass, with a
note, unless --build or --full was given).
"""
import ast, glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
BUILD_INPUTS = ("xios/", "tests/", "tools/build_", "tools/mk", "tools/cpm86.py", "tools/cpmdisk.py", "tools/cpmimage.py", "tools/gensys.py", "tools/sysgen.py", "tools/check.py")
fails = []


def ok(msg):
    print("  ok    " + msg)


def fail(msg):
    fails.append(msg)
    print("  FAIL  " + msg)


def note(msg):
    print("  skip  " + msg)


def check_python():
    bad = 0
    for p in sorted(glob.glob(os.path.join(ROOT, "tools", "*.py"))):
        try:
            ast.parse(open(p, encoding="utf-8").read(), p)
        except SyntaxError as e:
            bad += 1
            fail("syntax error: %s line %s: %s" % (os.path.relpath(p, ROOT), e.lineno, e.msg))
    if not bad:
        ok("tools/*.py compile")


def check_suites():
    import build_pc1640, test86
    build = set(build_pc1640.SUITES)
    wanted = {"concurrency"}
    for name, s in test86.SUITES.items():
        for key in ("image", "image2"):
            if key in s:
                m = re.fullmatch(r"mpm86-(?:pc1640|pchd)-(.+)\.img", s[key])
                if not m:
                    fail("test86 suite %s: odd image name %s" % (name, s[key]))
                    continue
                tag = m.group(1)
                wanted.add("concurrency" if tag == "test" else tag)
    missing = sorted(wanted - build)
    unused = sorted(build - wanted)
    if missing:
        fail("test86.py needs build_pc1640.py suites that do not exist: %s" % ", ".join(missing))
    # suites that only exist in the build script are allowed if they are looked at by eye (switch) or a phase of another
    extra = [u for u in unused if u not in ("switch",)]
    if extra:
        fail("build_pc1640.py suites that no test86.py suite uses: %s" % ", ".join(extra))
    if not missing and not extra:
        ok("test86.py and build_pc1640.py agree on the suites")


def check_tickets():
    """Every ticket has a Status line; one that says done has no open box, and one that says "done, except ..." has one
    for the exception."""
    bad = 0
    for p in sorted(glob.glob(os.path.join(ROOT, ".scratch", "*", "issues", "*.md"))):
        text = open(p, encoding="utf-8").read()
        name = os.path.relpath(p, ROOT)
        m = re.search(r"^\*\*Status:\*\*(.*)$", text, re.M)
        if not m:
            bad += 1
            fail("%s: no **Status:** line" % name)
            continue
        status = m.group(1).strip().lower()
        open_boxes = len(re.findall(r"^- \[ \]", text, re.M))
        if status.startswith("done") and "except" not in status and open_boxes:
            bad += 1
            fail("%s: status is done but %d box(es) are unticked (tick them, or say \"done, except ...\")" % (name, open_boxes))
        if status.startswith("done") and "except" in status and not open_boxes:
            bad += 1
            fail("%s: status is \"done, except ...\" but no box is open for the exception (add one, or drop the \"except\")" % name)
    if not bad:
        ok("every ticket has a status, and none that is done has an open box")


def check_harness():
    """tools/test86.py judges the image under test: no literal path into the PC1640 build folder except its default."""
    bad = 0
    for n, line in enumerate(open(os.path.join(ROOT, "tools", "test86.py"), encoding="utf-8"), 1):
        if re.search(r"""["']build["']\s*,\s*["']pc1640["']|build[/\\]+pc1640""", line) and not line.lstrip().startswith("BUILD ="):
            bad += 1
            fail("tools/test86.py line %d: a literal build/pc1640 path (use BUILD, the folder of the image under test)" % n)
    if not bad:
        ok("test86.py has no hard-coded build/pc1640 path")


def check_sources():
    bad = []
    for p in glob.glob(os.path.join(ROOT, "xios", "*.A86")) + glob.glob(os.path.join(ROOT, "tests", "*.A86")) + glob.glob(os.path.join(ROOT, "xios", "*.DEF")):
        data = open(p, "rb").read()
        if b"\x00" in data or b"\x1a" in data[:-1]:
            bad.append(os.path.relpath(p, ROOT) + " has a NUL or ^Z byte")
        try:
            data.decode("ascii")
        except UnicodeDecodeError:
            bad.append(os.path.relpath(p, ROOT) + " has non-ASCII characters (the DRI tools read 7-bit text)")
    if bad:
        for b in bad:
            fail(b)
    else:
        ok("assembler sources are plain 7-bit text")


def check_settings():
    """The system generation settings (tools/sysgen.py): the files in the repository load, a saved file reads
    back, GENSYS gets its answers in order, and values the system cannot support are refused."""
    import tempfile, sysgen
    problems = []
    try:
        for hd in (False, True):
            v = sysgen.defaults()
            if sysgen.validate(v, hd) != ([], []):
                problems.append("the shipped values do not pass their own checks")
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, "s.ini")
                sysgen.save(path, v, hd)
                if sysgen.load(path, hd) != v:
                    problems.append("a saved settings file reads back differently")
            if sysgen.ask(v, hd, read=lambda p: "", say=lambda s: None) != v:
                problems.append("pressing Enter at every question changes a value")
            keys = sysgen.answers(v, hd)
            drive = "C" if hd else "A"
            tail = ["FFFF", "Y", "Y", "Y", "Y"]      # the status line is on by default: STATUS is one more RSP answered Y
            if keys[:8] != ["Y", "1008", "2", "1", "5", "N", "32", drive] or keys[-5:] != tail:
                problems.append("GENSYS would get the wrong answers: %s" % keys)
            off = dict(v, statusline="N")
            if sysgen.answers(off, hd)[-4:] != tail[:4] or len(sysgen.answers(off, hd)) != len(keys) - 1:
                problems.append("without the status line GENSYS would get the wrong answers")
            if [sysgen.attribute(t) for t in ("1f", "7", "1Fh")] != ["1F", "07", "1F"]:
                problems.append("the status line attribute is read wrongly")
            for bad in ("0", "100", "xx", ""):
                if sysgen.validate(dict(v, statusattr=bad), hd)[0] == []:
                    problems.append("the status line attribute %r is accepted" % bad)
            if sysgen.answers(dict(v, statusattr="1F"), hd) != keys:       # not a GENSYS question
                problems.append("the status line attribute changes GENSYS's answers")
            if sysgen.answers(dict(v, terminal="VT100"), hd) != keys:
                problems.append("the terminal setting reaches GENSYS")
            for key, bad in (("consoles", "9"), ("printers", "3"), ("ticks_per_second", "3C"), ("os_start", "800"),
                             ("system_drive", "D"), ("partitions", "2000:2000, 3000:1000"),
                             ("partitions", "9000:2000"), ("TMP", "N"), ("open_files_per_process", "30"),
                             ("terminal", "ADM3A")):
                if not sysgen.validate(dict(v, **{key: bad}), hd)[0]:
                    problems.append("%s = %s is accepted" % (key, bad))
        sysgen.load(os.path.join(ROOT, "tests", "sysgen-test.ini"), False)
    except (sysgen.SettingsError, EOFError) as e:
        problems.append(str(e))
    if problems:
        fail("system settings: " + "; ".join(sorted(set(problems))))
    else:
        ok("the system generation settings are read, asked and checked")


def check_keep():
    """A disk image built again keeps the user's files (tools/cpmimage.py)."""
    import tempfile, cpmimage, mkfloppy, test86
    doc = bytes(range(256)) * 150               # 38400 bytes: several directory extents
    with tempfile.TemporaryDirectory() as tmp:
        def image(files):
            path = os.path.join(tmp, "x.img")
            mkfloppy.build(path, bytes(128), bytes(128), files)
            return bytearray(open(path, "rb").read())
        old = image([("SYS.CMD", b"old system" * 100), ("MINE.TXT", doc)])
        for i in range(64):                     # put the document in user area 1
            o = mkfloppy.DIR_OFF + i * 32
            if old[o + 1:o + 5] == b"MINE":
                old[o] = 1
        new = image([("SYS.CMD", b"new system" * 900), ("OTHER.CMD", b"x" * 5000)])
        kept = cpmimage.carry_over(bytes(old), new, cpmimage.Layout(mkfloppy, 64, 1))
    got = test86.read_file(bytes(new), "MINE.TXT", 1)
    problems = test86.check_alloc(bytes(new))
    if kept != [(1, "MINE.TXT")] or got is None or got[:len(doc)] != doc:
        fail("rebuilding an image loses or changes the user's files")
    elif problems or not test86.read_file(bytes(new), "SYS.CMD").startswith(b"new system"):
        fail("rebuilding an image damages it: %s" % "; ".join(problems[:3]))
    else:
        ok("a rebuilt disk image keeps the user's files")


def check_diskimage():
    """The disk image tool (tools/cpmdisk.py): what it writes it reads back, and so does the tests' own reader."""
    import contextlib, io, tempfile, cpmdisk, test86
    data = lambda n: bytes((i * 7 + i // 251) & 0xFF for i in range(n))
    pad = lambda d: d + b"\x1a" * (-len(d) % 128)
    # around a record, a block, the 16K logical extent and a directory entry; "hd" also passes 512K (byte S2)
    sizes = [0, 1, 2048, 4097, 16384, 16385, 32768, 32769]
    wrong = []
    for name, fmt in cpmdisk.FORMATS.items():
        vol = cpmdisk.Volume(cpmdisk.blank(fmt))
        files = [(0, "F%d.DAT" % n, data(n)) for n in sizes] + [(3, "F1.DAT", b"user three")]
        if name == "hd":
            files.append((0, "BIG.DAT", data(700000)))
        for user, f, d in files:
            vol.put(f, d, user)
        vol.delete("F4097.DAT")
        vol.put("F2048.DAT", data(9000), replace=True)
        files = [(u, f, data(9000) if f == "F2048.DAT" else d) for u, f, d in files if f != "F4097.DAT"]
        wrong += ["%s %d:%s" % (name, u, f) for u, f, d in files if vol.read(f, u) != pad(d)]
        wrong += ["%s %s" % (name, p) for p in vol.problems()]
        if vol.read("F4097.DAT") is not None or len(vol.files()) != len(files):
            wrong.append(name + " delete")
        if name == "360":
            img = bytes(vol.img)
            wrong += ["test86 reads %d:%s differently" % (u, f) for u, f, d in files
                      if d and test86.read_file(img, f, u) != pad(d)]
            wrong += test86.check_alloc(img)
    ibm = cpmdisk.Volume(cpmdisk.blank(cpmdisk.FORMATS["320"]))  # its track order: head 0 out, head 1 back
    ibm.put("FILL.DAT", b"".join(bytes([b]) * 2048 for b in range(1, 158)))
    # block: (cylinder, head, sector counted from 0); the directory is block 0, at cylinder 1, head 0
    for b, (c, h, s) in {1: (1, 0, 4), 2: (2, 0, 0), 77: (39, 0, 4), 78: (39, 1, 0), 157: (0, 1, 4)}.items():
        if ibm.img[((c * 2 + h) * 8 + s) * 512] != b:
            wrong.append("320: block %d is not at cylinder %d head %d" % (b, c, h))
    if ibm.img[511] != 1 or ibm.img[8192:8196] != b"\0FIL":
        wrong.append("320: format byte or directory")
    hole = cpmdisk.Volume(cpmdisk.blank(cpmdisk.FORMATS["360"]))
    hole.put("SPARSE.DAT", b"a" * 6144)
    o = hole.fmt.dir_off + 17                   # the second block pointer: unallocated, as after a random write
    hole.img[o] = 0
    if hole.read("SPARSE.DAT") != b"a" * 2048 + bytes(2048) + b"a" * 2048:
        wrong.append("hole in a random-access file")
    with tempfile.TemporaryDirectory() as tmp:  # the command line, and that a failed command changes nothing
        img, doc = os.path.join(tmp, "d.img"), os.path.join(tmp, "doc.txt")
        open(doc, "wb").write(b"hello\r\n")
        open(os.path.join(tmp, "huge.dat"), "wb").write(bytes(400000))
        with contextlib.redirect_stdout(io.StringIO()):
            for args in (["new", img], ["put", img, doc, "--user", "2"], ["list", img], ["check", img],
                         ["get", img, "*.TXT", "--user", "2", "--to", os.path.join(tmp, "out"), "--text"]):
                cpmdisk.main(args)
            before = open(img, "rb").read()
            for args in (["put", img, doc, os.path.join(tmp, "huge.dat")], ["put", img, doc, "--user", "2"],
                         ["rm", img, "NOSUCH.*"]):
                try:
                    cpmdisk.main(args)
                    wrong.append("no error: " + args[0])
                except SystemExit:
                    pass
        if open(img, "rb").read() != before:
            wrong.append("a failed command changed the image")
        if open(os.path.join(tmp, "out", "DOC.TXT"), "rb").read() != b"hello\r\n":
            wrong.append("get --text")
    if wrong:
        fail("disk image tool: " + "; ".join(wrong[:5]))
    else:
        ok("the disk image tool reads back what it writes")


def check_manual():
    """docs/disk-tool.md names every command and option of tools/cpmdisk.py."""
    code = open(os.path.join(ROOT, "tools", "cpmdisk.py"), encoding="utf-8").read()
    manual = open(os.path.join(ROOT, "docs", "disk-tool.md"), encoding="utf-8").read()
    wanted = ["### " + c for c in re.findall(r'command\("(\w+)"', code)]
    wanted += sorted(set(re.findall(r'add_argument\("(--[a-z-]+)"', code)))
    missing = [w for w in wanted if w not in manual]
    if missing:
        fail("docs/disk-tool.md does not describe: %s" % ", ".join(missing))
    else:
        ok("the disk tool's manual names every command and option")


def check_manifest():
    """The image manifests in images/ have the right shape; a hand-made bad one is refused; the build knows
    --freshbuild and the exporter's options are in the manual."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import imagemanifest
    folder = os.path.join(ROOT, "images")
    names = sorted(f for f in os.listdir(folder) if f.endswith(".json")) if os.path.isdir(folder) else []
    bad = []
    for n in names:
        try:
            imagemanifest.load(os.path.join(folder, n))
        except imagemanifest.ManifestError as e:
            bad.append(str(e))
    broken = {"image": "hd", "contents": [{"user": 16, "source": {"type": "tape"}}]}
    probe = os.path.join(ROOT, "build", "check", "bad-manifest.json")
    os.makedirs(os.path.dirname(probe), exist_ok=True)
    open(probe, "w").write(__import__("json").dumps(broken))
    try:
        imagemanifest.load(probe)
        bad.append("a manifest with a bad user area and source was accepted")
    except imagemanifest.ManifestError:
        pass
    manual = open(os.path.join(ROOT, "docs", "image-manifest.md"), encoding="utf-8").read()
    code = open(os.path.join(ROOT, "tools", "export_userareas.py"), encoding="utf-8").read()
    wanted = sorted(set(re.findall(r'add_argument\("(--[a-z-]+)"', code))) + ["--freshbuild"]
    missing = [w for w in wanted if w not in manual]
    if missing:
        bad.append("docs/image-manifest.md does not describe: " + ", ".join(missing))
    if bad:
        fail("image manifests: " + "; ".join(bad))
    else:
        ok("the image manifests are well formed (%s) and their manual is complete" % ", ".join(names or ["none"]))


def check_divergences():
    """docs/divergences.md has a row for every numbered change tools/build_utils.py makes to DRI's source."""
    code = open(os.path.join(ROOT, "tools", "build_utils.py"), encoding="utf-8").read()
    doc = open(os.path.join(ROOT, "docs", "divergences.md"), encoding="utf-8").read()
    used = set(re.findall(r'marked\("(D\d+)"', code))
    listed = set(re.findall(r"^\| \*\*(D\d+)\*\* \|", doc, re.M))
    if not used or used != listed:
        fail("docs/divergences.md and build_utils.py disagree: changed in the code %s, listed %s"
             % (sorted(used), sorted(listed)))
    else:
        ok("every change to DRI source is listed in docs/divergences.md")


def toolchain_missing():
    for p in ("vendor/dri-src/x/04/XIOS.A86", "build/stock", "build/utils20/mpmstat.rsp"):
        if not os.path.exists(os.path.join(ROOT, p)):
            return p
    return None


def builds(extra_suites):
    why = toolchain_missing()
    if why:
        return note("builds: %s is missing (run tools/fetch.py, tools/build_stock.py, tools/build_utils.py)" % why) or False
    # into build/check: the images in build/pc1640 and build/pchd are the user's and are not touched
    scratch = lambda name: ["--image", os.path.join(ROOT, "build", "check", name)]
    jobs = [(scratch("floppy.img"), "floppy image"), (["--hd", "--no-apps"] + scratch("hd.img"), "HD image"),   # not the user's programs
            (["--hd", "--test", "hdfull"], "HD image with the test text"),
            (["--machine", "m24"] + scratch("m24-floppy.img"), "Olivetti M24 floppy image"),
            (["--machine", "m24", "--hd", "--no-apps"] + scratch("m24-hd.img"), "Olivetti M24 HD image")]
    if extra_suites:
        import build_pc1640
        jobs += [(["--test", s], "floppy suite %s" % s) for s in build_pc1640.SUITES if s not in ("hdp1", "hdp2", "hdfull", "hdboot", "wordstar", "wsshare", "hddrives", "dbase")]
        jobs += [(["--hd", "--test", s], "HD suite %s" % s) for s in ("hdboot", "hdp1", "hdp2", "wordstar", "wsshare", "hddrives", "dbase")]
    for args, what in jobs:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_pc1640.py")] + args, capture_output=True, text=True, cwd=ROOT)
        out = r.stdout + r.stderr
        if r.returncode or "wrote " not in out:
            fail("build of the %s failed: %s" % (what, " | ".join(out.strip().splitlines()[-3:])))
        else:
            ok("built the " + what)
    return True


def staged_files():
    r = subprocess.run(["git", "diff", "--cached", "--name-only"], capture_output=True, text=True, cwd=ROOT)
    return r.stdout.split()


def main():
    a = sys.argv[1:]
    if "--install" in a:
        subprocess.check_call(["git", "config", "core.hooksPath", ".githooks"], cwd=ROOT)
        print("git will now run .githooks/pre-commit (tools/check.py) before each commit")
        return
    full, force = "--full" in a, "--build" in a or "--full" in a
    print("checks:")
    check_python()
    check_suites()
    check_tickets()
    check_harness()
    check_sources()
    check_settings()
    check_keep()
    check_diskimage()
    check_manual()
    check_manifest()
    check_divergences()
    changed = staged_files() if "--staged" in a else []
    if force or any(f.startswith(BUILD_INPUTS) for f in changed) or ("--staged" not in a):
        builds(full)
    else:
        note("builds: nothing they depend on is staged")
    print("FAILED: %d" % len(fails) if fails else "all checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
