#!/usr/bin/env python3
"""Run DRI GENSYS (MP/M-86 2.1, D2/GENSYS.CMD) under emu2 in Docker and collect MPM.SYS.

Usage: gensys.py --modules DIR --out MPM.SYS [--xios XIOS.MPM] [--start 1008]
                 [--consoles 2] [--printers 1] [--ticks 32]
                 [--partition START:LEN ...] [--no-rsp NAME ...] [--answers FILE]

DIR holds SUP/RTM/MEM/CIO/BDOS/SYSDAT .MPM files, GENSYS.CMD and the RSPs.
All numbers are hex, as GENSYS reads them. An empty answer keeps the default.
--answers FILE types FILE's lines instead of building the answers from the options (tools/sysgen.py does).
Keys go on stdin: `emu2 -s` does not feed GENSYS's console read (BDOS 0Ah).
"""
import argparse, os, shutil, subprocess, sys, tempfile

IMAGE = "mpm86-cpm86host"
RSPS = ["MPMSTAT", "SHELL"]  # default prompt order in the 2.1 modules; override with --rsps


def docker(*args, **kw):
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    return subprocess.run(["docker", *args], env=env, **kw)


def answers(a):
    if a.answers:
        return "".join(l + "\r" for l in open(a.answers).read().split()) + "\r" * 10
    RSPS = a.rsps.split(",")
    v = ["Y",                 # delete old MPM.SYS
         a.start, a.consoles, a.printers,
         "",                  # total CCBs
         "",                  # compatibility attributes
         a.ticks,
         a.sysdrive, a.tmpdrive,
         "", "", "", "", "",          # locked x2, open x2, daylog
         "", "", "", "", "", ""]      # flags, extra PD, max paras, QCBs, qbuf, extra MD
    assert len(v) == 20
    for p in a.partition:
        s, l = p.split(":")
        v += [s, l]
    v.append("FFFF")
    for r in RSPS:
        v.append("N" if r in a.no_rsp else "")
    return "".join(x + "\r" for x in v) + "\r" * 10


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modules", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--xios")
    ap.add_argument("--start", default="1008")
    ap.add_argument("--consoles", default="2")
    ap.add_argument("--printers", default="1")
    ap.add_argument("--ticks", default="32")
    ap.add_argument("--sysdrive", default="", help="system drive letter (default: module default)")
    ap.add_argument("--tmpdrive", default="", help="temporary file drive letter")
    ap.add_argument("--partition", action="append", default=[])
    ap.add_argument("--no-rsp", action="append", default=[])
    ap.add_argument("--rsps", default="MPMSTAT,SHELL", help="RSPs GENSYS prompts for, in order (2.0 modules: TMP)")
    ap.add_argument("--answers", help="file of GENSYS answers, one a line (the other settings are then unused)")
    ap.add_argument("--log")
    a = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        work = os.path.join(tmp, "w")
        shutil.copytree(a.modules, work, copy_function=shutil.copyfile)
        for f in ("MPM.SYS",):
            if os.path.exists(os.path.join(work, f)):
                os.remove(os.path.join(work, f))
        if a.xios:
            shutil.copy(a.xios, os.path.join(work, "XIOS.MPM"))
        with open(os.path.join(work, "K.TXT"), "w", newline="") as f:
            f.write(answers(a))
        cid = docker("create", "-t", "-w", "/work", IMAGE, "sh", "-c",
                     "timeout 120 emu2 GENSYS.CMD < K.TXT",
                     capture_output=True, text=True).stdout.strip()
        try:
            docker("cp", work + os.sep + ".", cid + ":/work", check=True)
            r = docker("start", "-a", cid, capture_output=True, text=True)
            out = r.stdout.replace("\r", "")
            out = "\n".join(l for l in out.split("\n") if l.strip() not in ("?", ""))
            if a.log:
                open(a.log, "w").write(out)
            print(out)
            if "GENSYS DONE" not in out:
                sys.exit("GENSYS did not finish")
            for n in ("MPM.SYS", "mpm.sys"):
                if docker("cp", cid + ":/work/" + n, a.out, capture_output=True).returncode == 0:
                    break
            else:
                sys.exit("MPM.SYS not found in container")
        finally:
            docker("rm", "-f", cid, capture_output=True)
    print("wrote", a.out, os.path.getsize(a.out), "bytes")


if __name__ == "__main__":
    main()
