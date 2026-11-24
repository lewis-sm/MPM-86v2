"""Run CP/M-86 tools (ASM86, GENCMD, PIP, GENDEF, GENSYS...) under emu2 in the mpm86-cpm86host image.

run(workdir, steps) copies workdir into a throwaway container, runs each shell step
sequentially (`emu2 tool.cmd args`), copies the result back over workdir, returns the log.
Source files for CP/M tools must have CRLF line endings; use crlf() when copying text in.
"""
import os, subprocess, shutil

IMAGE = "mpm86-cpm86host"


def _docker(*a, **kw):
    return subprocess.run(["docker", *a], env=dict(os.environ, MSYS_NO_PATHCONV="1"), **kw)


def crlf(src, dst):
    data = open(src, "rb").read().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    open(dst, "wb").write(data)


def run(workdir, steps, stdin_file=None):
    open(os.path.join(workdir, "steps.sh"), "w", newline="\n").write("\n".join(steps) + "\n")
    cid = _docker("create", "-t", "-w", "/work", IMAGE, "sh", "steps.sh",
                  capture_output=True, text=True).stdout.strip()
    try:
        _docker("cp", workdir + os.sep + ".", cid + ":/work", check=True)
        r = _docker("start", "-a", cid, capture_output=True, text=True)
        _docker("cp", cid + ":/work/.", workdir, check=True)
    finally:
        _docker("rm", "-f", cid, capture_output=True)
    return r.stdout.replace("\r", "")
