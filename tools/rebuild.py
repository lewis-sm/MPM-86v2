#!/usr/bin/env python3
"""From a clean checkout to passing tests, in one command: the project's "done" check.

  python tools/rebuild.py          fetch, build everything, run the floppy and hard-disk acceptance tests
  python tools/rebuild.py --full   ... and every other 86Box suite

Needs Python 3, git, a running Docker, 86Box (set MPM_86BOX if it is not in a standard place), network
access, and the manual download that `python tools/fetch.py --list` describes. build/stock, build/utils20,
build/pc1640 and build/pchd are emptied first, so nothing from an earlier build can pass for a new one,
except your own disk images, which are built again keeping the files you saved on them. Applications whose
archive is in vendor/apps are installed and put on the hard-disk image.
The first failing preparation step ends the run; the tests all run. The last line is PASS or FAIL, and
the exit status is 0 only for PASS.
"""
import argparse, glob, os, shutil, stat, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cpm86, machines, test86

# (suite, needs the hard disk): the first two prove "boots and runs concurrent processes" on both media
ACCEPTANCE = [("concurrency", False), ("hdfull", True)]
EXTRA = [("consoles", False), ("terminal", False), ("serial", False), ("noprinter", False), ("parallel", False), ("sysgen", False), ("statusrow", False),
         ("utils", False), ("hdboot", True), ("hddrives", True), ("hdpersist", True)]
START = time.time()


def finish(failed):
    mins, secs = divmod(int(time.time() - START), 60)
    print("\n%s  (%d min %02d s)" % ("FAIL: " + ", ".join(failed) if failed else "PASS", mins, secs), flush=True)
    sys.exit(1 if failed else 0)


def run(what, cmd):
    print("\n=== %s" % what, flush=True)
    return subprocess.run(cmd, cwd=ROOT).returncode == 0


def tool(name, *args):
    return [sys.executable, os.path.join(ROOT, "tools", name), *args]


def preflight():
    """Fail now, not after minutes of building, when a program the run needs is not there."""
    for prog in ("git", "docker"):
        if not shutil.which(prog):
            sys.exit("FAIL: %s not found on PATH" % prog)
    if subprocess.run(["docker", "info"], capture_output=True).returncode:
        sys.exit("FAIL: Docker is not running (docker info failed)")
    test86.find_86box()        # exits with its own message


def hand_run_configs():
    """86Box configs for running the images by hand; an existing one is the user's and is left alone."""
    for machine, p in machines.PROFILES.items():
        for hd in (False, True):
            # build/86box, build/86box-hd (the PC1640); build/86box-m24, build/86box-m24-hd
            vmdir = os.path.join(ROOT, "build", "86box" + ("" if machine == machines.DEFAULT else "-" + machine) + ("-hd" if hd else ""))
            if not os.path.exists(os.path.join(vmdir, "86box.cfg")):
                test86.MACHINE = machine
                test86.write_config(vmdir, os.path.join(machines.build_dir(machine, hd), "mpm86-%s.img" % machines.tag(machine, hd)), hd)
    test86.MACHINE = machines.DEFAULT


# (install script, the archive the user supplies)
APPS = [("install_wordstar.py", "vendor/apps/wordstar/*.7z"), ("install_dbase.py", "vendor/apps/dbaseii/*.zip")]


def empty_tree(path, keep=()):
    """Remove everything in PATH (read-only files too, which Windows refuses to delete as they are), except the
    files directly in it that are named in KEEP."""
    for d, dirs, files in os.walk(path, topdown=False):
        for f in files:
            if d != path or f not in keep:
                os.chmod(os.path.join(d, f), stat.S_IREAD | stat.S_IWRITE)
                os.remove(os.path.join(d, f))
        for sub in dirs:
            os.rmdir(os.path.join(d, sub))


def main():
    ap = argparse.ArgumentParser(description="Fetch, build and test everything")
    ap.add_argument("--full", action="store_true", help="run every 86Box suite, not just the acceptance tests")
    a = ap.parse_args()
    preflight()
    for d in ("stock", "utils20", "pc1640", "pchd"):
        tag = "mpm86-%s" % d
        empty_tree(os.path.join(ROOT, "build", d), (tag + ".img", tag + ".previous.img"))
    installs = [("install " + script[8:-3], tool(script)) for script, archive in APPS
                if glob.glob(os.path.join(ROOT, archive))]

    steps = [
        ("fetch the vendor material", tool("fetch.py", "--required")),
        ("build the Docker image", ["docker", "build", "-t", cpm86.IMAGE, os.path.join(ROOT, "tools", "docker")]),
        ("rebuild the stock MP/M-86 modules", tool("build_stock.py")),
        ("rebuild the utilities", tool("build_utils.py")),
        *installs,
        ("build the floppy image", tool("build_pc1640.py")),
        ("build the hard-disk image", tool("build_pc1640.py", "--hd")),
    ]
    for what, cmd in steps:
        if not run(what, cmd):
            finish([what])
    hand_run_configs()

    failed = []
    for suite, hd in ACCEPTANCE + (EXTRA if a.full else []):
        args = ["--build", "--suite", suite] + (["--hd"] if hd else [])
        if not run("86Box test: " + suite, tool("test86.py", *args)):
            failed.append("test " + suite)
    finish(failed)


if __name__ == "__main__":
    main()
