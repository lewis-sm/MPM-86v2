"""Machine profiles: what differs between the target machines, in one place.

tools/build.py (--machine NAME, or tools/build_m24.py) and tools/test86.py (--machine NAME) read this table.
A profile names the build folders and image names, the settings and manifest files, the BIOS hard-disk head
count the build starts from, and how 86Box is set up. See docs/machines.md.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# floppy / hd: the build folder under build/ and the tag in the image names (build/<floppy>/mpm86-<floppy>.img)
PROFILES = {
    "pc1640": {
        "title": "Amstrad PC1640",
        "floppy": "pc1640", "hd": "pchd",
        "settings": {"floppy": "sysgen-floppy.ini", "hd": "sysgen-hd.ini"},
        "manifest": "images/pc1640hd-default.json",
        "hd_heads": 4,                  # what the PC1640 BIOS reports for the 20 MB drive
        "drive_a": ("360",),            # the floppy formats its drive A: may be (--drive-a); 360K only: BIOS limit
        "bios_720_head_bit": False,
        "rtc_year0": 0,                 # 0: the date comes from the BIOS (INT 1Ah)
        "box86": {"machine": "pc1640", "speed": 7159092, "hdc": "st506_xt_wd1002a_wx1"},
    },
    "m24": {
        "title": "Olivetti M24",
        "floppy": "m24", "hd": "m24hd",
        "settings": {"floppy": "sysgen-m24-floppy.ini", "hd": "sysgen-m24-hd.ini"},
        "manifest": "images/m24hd-default.json",
        "hd_heads": 5,                  # the M24 BIOS sets the 86Box controller to 5 heads; only a fallback, the XIOS asks the BIOS (docs/research/pce-m24.md)
        "drive_a": ("360", "720"),      # the BIOS takes 360K and 720K drives only (ticket 34, docs/machines.md)
        "bios_720_head_bit": True,      # with 3.5" 720K drives the M24 BIOS double-steps unless bit 7 of the head number
                                        # is set: needed to read an 80-track disk (docs/machines.md)
        "edit_keys": {"insert": 0x56, "home": 0x57, "delete": 0x58, "end": 0x59},   # its BIOS's scan codes for the keys the PC calls
                                        # Insert, Home, Delete and End (86Box: the M24's F13 to F16; docs/research/olivetti-m24.md)
        "rtc_year0": 2024,              # the MM58174 keeps the year modulo 8: the XIOS reads the clock chip itself and
                                        # takes the year in 2024..2031 (move this on when 2031 has passed and rebuild)
        "box86": {"machine": "m24", "speed": 8000000, "hdc": "internal"},
    },
    # A 286 AT-class machine (ticket 22). The XIOS is the PC1640's, unchanged, so it shares that machine's settings:
    # only the emulated machine differs. It has its own build folders and images (ticket 37). Its BIOS needs a video card, an AT keyboard and a valid
    # CMOS (tools/test86.py writes one); see docs/research/at286.md.
    "at386sx": {
        "title": "AT-class 386SX (Award BIOS, OPTi 291)",
        "floppy": "at386sx", "hd": "at386sxhd",
        "settings": {"floppy": "sysgen-floppy.ini", "hd": "sysgen-hd.ini"},
        "manifest": "images/at286hd-default.json",
        "hd_heads": 4,                  # AT drive type 2, as the 286
        "drive_a": ("360", "720", "1200", "1440"),
        "bios_720_head_bit": False,
        "rtc_year0": 0,
        "box86": {"machine": "awardsx", "cpu": "i386sx", "speed": 25000000, "hdc": "ide_isa",
                  "gfx": "ega", "cmos_video": 0, "keyboard": "keyboard_at", "ram": 2048, "cmos_ext": 1024, "cmos": True},
    },
    "at386dx": {
        "title": "AT-class 386DX (Award BIOS, OPTi 495)",
        "floppy": "at386dx", "hd": "at386dxhd",
        "settings": {"floppy": "sysgen-floppy.ini", "hd": "sysgen-hd.ini"},
        "manifest": "images/at286hd-default.json",
        "hd_heads": 4,
        "drive_a": ("360", "720", "1200", "1440"),
        "bios_720_head_bit": False,
        "rtc_year0": 0,
        "box86": {"machine": "award495", "cpu": "i386dx", "speed": 40000000, "hdc": "ide_isa",
                  "gfx": "ega", "cmos_video": 0, "keyboard": "keyboard_at", "ram": 4096, "cmos_ext": 3072, "cmos": True},
    },
    "at286": {
        "title": "AT-class 286 (Award BIOS)",
        "floppy": "at286", "hd": "at286hd",
        "settings": {"floppy": "sysgen-floppy.ini", "hd": "sysgen-hd.ini"},
        "manifest": "images/at286hd-default.json",
        "hd_heads": 4,                  # AT drive type 2: 615 x 4 x 17, the same disk as the PC1640's
        "drive_a": ("360", "720", "1200", "1440"),      # CMOS floppy types 1, 3, 2, 4
        "bios_720_head_bit": False,
        "rtc_year0": 0,                 # the date comes from the BIOS (INT 1Ah)
        "box86": {"machine": "award286", "speed": 8000000, "hdc": "ide_isa",
                  "gfx": "ega", "cmos_video": 0, "keyboard": "keyboard_at", "ram": 1024, "cmos": True},
    },
}
DEFAULT = "pc1640"


FLOPPY_FORMATS = ("360", "720", "1200", "1440")           # tools/cpmdisk.py FORMATS
DRIVE_TYPES = {"360": "525_2dd", "720": "35_2dd", "1200": "525_2hd", "1440": "35_2hd"}   # the 86Box drive for each


def get(name):
    return PROFILES[name]


def tag(name, hd):
    return PROFILES[name]["hd" if hd else "floppy"]


def build_dir(name, hd, drive_b="360", drive_a="360"):
    """The build folder; a build whose drive A: (--drive-a) or B: (--drive-b) is not a 360K floppy has its own,
    with -a or -b and the format added (-a720, -b1440)."""
    return os.path.join(ROOT, "build", tag(name, hd) + ("-a" + drive_a if drive_a != "360" else "-b" + drive_b if drive_b != "360" else ""))


def settings_path(name, hd):
    return os.path.join(ROOT, PROFILES[name]["settings"]["hd" if hd else "floppy"])


def image_name(name, hd, pc1640_name):
    """The image file name for this machine, from the PC1640 name a suite lists (mpm86-pc1640-x.img, mpm86-pchd-x.img)."""
    p = PROFILES[name]
    n = pc1640_name.replace("pchd", "\0hd\0").replace("pc1640", "\0hd\0" if hd else "\0fl\0")
    return n.replace("\0hd\0", p["hd"]).replace("\0fl\0", p["floppy"])
