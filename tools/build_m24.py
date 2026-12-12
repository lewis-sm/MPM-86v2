#!/usr/bin/env python3
"""Build the Olivetti M24 images: the same as build_pc1640.py --machine m24.

    python tools/build_m24.py                  floppy image  build/m24/mpm86-m24.img
    python tools/build_m24.py --hd             hard-disk image  build/m24hd/mpm86-m24hd.img
    python tools/build_m24.py --hd --freshbuild images/m24hd-default.json

The machine's settings are in tools/machines.py (docs/machines.md). Every other option is build_pc1640.py's.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_pc1640

if __name__ == "__main__":
    sys.argv[1:1] = ["--machine", "m24"]
    build_pc1640.main()
