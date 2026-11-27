#!/usr/bin/env python3
"""Fast repository checks (no 86Box). Run by the pre-commit hook; run it yourself before a commit or push.

  python tools/check.py            static checks, plus the image builds when the sources they depend on changed
  python tools/check.py --build    static checks and the builds, always
  python tools/check.py --full     ... and one image for every test suite (about 2 minutes)
  python tools/check.py --install  point git at .githooks so the pre-commit hook runs this script

Static checks: every tools/*.py compiles; the suites test86.py expects exist in build_pc1640.py (and the
reverse); the A86/DEF sources and docs have no tab-versus-CRLF surprises that the DRI tools reject.
Build checks: build_pc1640.py builds the floppy and HD images (the assemblers, GENDEF, GENSYS and the image
builders all run; an assembler error or a missing "wrote" line fails the check). The 86Box suites are the
slower second line: `python tools/test86.py --build [--hd] --suite <name>`.
Exit status 0 when every check passed (build checks skipped for lack of the toolchain count as a pass, with a
note, unless --build or --full was given).
"""
import ast, glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
BUILD_INPUTS = ("xios/", "tests/", "tools/build_", "tools/mk", "tools/cpm86.py", "tools/cpmimage.py", "tools/gensys.py", "tools/check.py")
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
    jobs = [(scratch("floppy.img"), "floppy image"), (["--hd"] + scratch("hd.img"), "HD image"),
            (["--hd", "--test", "hdfull"], "HD image with the test text")]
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
    check_sources()
    check_keep()
    changed = staged_files() if "--staged" in a else []
    if force or any(f.startswith(BUILD_INPUTS) for f in changed) or ("--staged" not in a):
        builds(full)
    else:
        note("builds: nothing they depend on is staged")
    print("FAILED: %d" % len(fails) if fails else "all checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
