#!/usr/bin/env python3
"""Set up the user's copy of dBASE II for CP/M-86 for this system.

  python tools/install_dbase.py [archive.zip]

Needs the Docker image mpm86-cpm86host and the CP/M-86 release of dBASE II (a zip holding DBASEII.ZIP, with
DBASE.CMD) in vendor/apps/dbaseii/ (the user supplies it; dBASE II is proprietary and never part of this
repository). Ashton-Tate's installer (INSTALL.CMD) runs under emu2 and is answered with one letter: terminal
G, Heath 89 (the XIOS understands its control codes). The result, ready for
`build_pc1640.py --hd --add build/apps/dbase`, is in build/apps/dbase; its .shared file lets both consoles run
it at once.
"""
import glob, io, os, shutil, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cpm86

OUT = os.path.join(ROOT, "build", "apps", "dbase")
INSTALLER = ("INSTALL.CMD", "INSTALL.DAT")
PROGRAM = ("DBASE.CMD", "DBASEOVR.COM", "DBASEMSG.TXT")
KEYS = "G"          # menu 1: HEATH 89


def collect(data, found):
    """Add {NAME: contents} of a zip (and of zips inside it) to FOUND; member paths are not used."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for member in z.namelist():
            name = os.path.basename(member).upper()
            if name.endswith(".ZIP"):
                collect(z.read(member), found)
            elif name:
                found[name] = z.read(member)


def main():
    archives = sys.argv[1:] or glob.glob(os.path.join(ROOT, "vendor", "apps", "dbaseii", "*.zip"))
    if len(archives) != 1:
        sys.exit("expected one dBASE II zip in vendor/apps/dbaseii/ (or name it on the command line)")
    files = {}
    collect(open(archives[0], "rb").read(), files)
    missing = [n for n in INSTALLER + PROGRAM if n not in files]
    if missing:
        sys.exit("not the CP/M-86 release of dBASE II; the archive lacks " + ", ".join(missing))
    with tempfile.TemporaryDirectory() as work:
        for name in INSTALLER + PROGRAM:
            with open(os.path.join(work, name), "wb") as f:
                f.write(files[name])
        with open(os.path.join(work, "K.TXT"), "wb") as f:
            f.write(KEYS.encode("ascii"))
        log = cpm86.run(work, ["timeout 20 emu2 INSTALL.CMD < K.TXT | head -c 200000 > install.log"])
        logfile = os.path.join(work, "install.log")
        text = open(logfile, "rb").read().decode("latin1") if os.path.exists(logfile) else log
        byname = {f.upper(): os.path.join(work, f) for f in os.listdir(work)}
        patched = open(byname["DBASE.CMD"], "rb").read()
        if "INSTALLATION COMPLETE" not in text or patched == files["DBASE.CMD"] or b"\x1bE" not in patched:
            sys.exit("the installer did not finish as expected; last output:\n" + text[-1500:])
        shutil.rmtree(OUT, ignore_errors=True)
        os.makedirs(OUT)
        for name in PROGRAM:
            shutil.copyfile(byname[name], os.path.join(OUT, name))
        with open(os.path.join(OUT, ".shared"), "w", newline="\n") as f:
            f.write("".join(n + "\n" for n in PROGRAM))
    print("wrote", OUT, ":", ", ".join(PROGRAM), "(shared)")


if __name__ == "__main__":
    main()
