"""The system generation settings: what MP/M-86's GENSYS asks, kept in a file and applied by build_pc1640.py.

The 2.0 source archive has no GENSYS (source or program), so DRI's 2.1 GENSYS runs on the PC (tools/gensys.py).
This module keeps its answers in sysgen-hd.ini / sysgen-floppy.ini, checks them against what our XIOS and boot
process support, asks for them as GENSYS does (build_pc1640.py --gensys), and turns them into the keys GENSYS
reads.  All numbers are hexadecimal, as in GENSYS.  See docs/sysgen.md.
"""
import configparser, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = 0xA000            # the first paragraph above the 640K of RAM
# The PC1640's video memory holds 8 text pages. With more than 8 consoles, consoles 7 and up share page 7 and
# keep their screens in RAM (one 4K page each, 100h paragraphs), at the top of memory: docs/research/consoles.md
DIRECT_PAGES = 7
PAGE_PARAS = 0x100
RSPS = ["CLOCK", "MPMSTAT", "TMP"]      # the order GENSYS asks about them
TERMINALS = ["H19", "VT100"]            # what a console can start as, in the order of the XIOS's termdef


class SettingsError(Exception):
    pass


class Question:
    def __init__(self, section, key, prompt, default, kind, low=0, high=0xFF, fixed=None, help=""):
        """KIND: "num" (hex, LOW..HIGH), "yn", "drive". FIXED: why the value cannot be anything but DEFAULT."""
        self.section, self.key, self.prompt, self.default, self.kind = section, key, prompt, default, kind
        self.low, self.high, self.fixed, self.help = low, high, fixed, help


def Q(*a, **kw):
    return Question("system", *a, **kw)


# in the order GENSYS asks
QUESTIONS = [
    Q("os_start", "Starting paragraph of Operating System", "1008", "num",
      fixed="the boot process loads the system there"),
    Q("consoles", "Number Of System Consoles", "2", "num", 1, 16,
      help="1-16; Alt-F1 to Alt-F10 show consoles 0-9, Alt-1 to Alt-6 show 10-15. The XIOS is built for this number. "
           "More than 8 need memory: see the note under [memory]."),
    Q("printers", "Number Of System Printers", "1", "num", 1, 2,
      help="1 = the parallel port (printer 0); 2 = also COM1 (printer 1)"),
    Q("character_control_blocks", "Total Character Control Blocks", "5", "num", 1,
      help="at least consoles + printers"),
    Q("compatibility_attributes", "Enable Compatibility Attributes", "N", "yn"),
    Q("ticks_per_second", "Number of Ticks Per Second", "32", "num",
      fixed="the XIOS sets the timer to 50 (32 hex) a second"),
    Q("system_drive", "System Drive", "boot", "drive",
      help="where commands are looked for; boot = the disk being built"),
    Q("temporary_drive", "Temporary File Drive", "boot", "drive", help="boot = the disk being built"),
    Q("locked_records_per_process", "Maximum Locked Records per Process", "10", "num"),
    Q("locked_records_total", "Total Locked Records in System", "20", "num"),
    Q("open_files_per_process", "Maximum Open Files per Process", "10", "num", 1),
    Q("open_files_total", "Total Open Files in System", "20", "num", 1),
    Q("day_file_logging", "Day File Logging at Console", "Y", "yn", help="show the time as each command loads"),
    Q("flags", "Number Of Flags", "20", "num", 3, help="the XIOS uses flags 1 and 2"),
    Q("extra_process_descriptors", "Number Of Extra Process Descriptors", "20", "num"),
    Q("max_paragraphs_per_process", "Maximum Paragraphs Per Process", "FFFF", "num", 1, 0xFFFF),
    Q("queue_control_blocks", "Number Of Queue Control Blocks", "20", "num", 1),
    Q("queue_buffer_bytes", "Size Of Queue Buffer Area in Bytes", "200", "num", 1, 0xFFFF),
    Q("extra_memory_descriptors", "Number Of Extra Memory Descriptors", "30", "num"),
]
BY_KEY = {q.key: q for q in QUESTIONS}
# smaller values than the project ships with are allowed but nobody has tried them
CAUTION = ("flags", "extra_process_descriptors", "queue_control_blocks", "queue_buffer_bytes",
           "extra_memory_descriptors")
DEFAULT_PARTITIONS = ", ".join("%X:1000" % s for s in range(0x2000, 0xA000, 0x1000))
PARTITIONS_HELP = "start:length in paragraphs (16 bytes), separated by commas; 1000 = 64K; all below A000"
# shown in the settings file, under the partitions
PARTITIONS_NOTE = ["With more than 8 consoles the XIOS keeps the screens of consoles 7 and up in RAM at the top of the",
                   "640K (4K each: 9 consoles from 9F00, 16 consoles from 9700). MP/M gives programs only the memory in",
                   "these partitions and knows nothing of that RAM, so the partitions must end below it, or programs",
                   "and screens would overwrite each other. The build refuses settings that overlap. For 16 consoles:",
                   "2000:1000, 3000:1000, 4000:1000, 5000:1000, 6000:1000, 7000:1000, 8000:1000, 9000:700"]


def defaults():
    v = {q.key: q.default for q in QUESTIONS}
    v["partitions"] = DEFAULT_PARTITIONS
    for r in RSPS:
        v[r] = "Y"
    v["terminal"] = "H19"       # not a GENSYS question: our XIOS's
    v["statusline"] = "Y"       # likewise: row 25 kept for the status line (ticket 35)
    v["statusattr"] = "70"      # likewise: its video attribute (70 = reverse video)
    return v


def default_path(hd):
    return os.path.join(ROOT, "sysgen-%s.ini" % ("hd" if hd else "floppy"))


def boot_drive(hd):
    return "C" if hd else "A"


def drives(hd):
    return "ABC" if hd else "AB"


def drive_letter(value, hd):
    return boot_drive(hd) if value.lower() == "boot" else value.upper().rstrip(":")


def clean(q, text, hd):
    """TEXT as an answer to question Q, in the form it is stored. Raises SettingsError."""
    t = text.strip()
    if q.kind == "yn":
        if t.upper() not in ("Y", "N"):
            raise SettingsError("answer Y or N, not %r" % t)
        value = t.upper()
    elif q.kind == "drive":
        if t.lower() == "boot":
            return "boot"
        value = t.upper().rstrip(":")
        if len(value) != 1 or value not in drives(hd):
            raise SettingsError("the drives of this system are %s (or boot), not %r"
                                % (", ".join(drives(hd)), t))
    else:
        if not re.fullmatch(r"[0-9A-Fa-f]{1,4}", t):
            raise SettingsError("%r is not a hexadecimal number" % t)
        n = int(t, 16)
        if q.fixed and n != int(q.default, 16):
            raise SettingsError("must stay %s: %s" % (q.default, q.fixed))
        if not q.fixed and not q.low <= n <= q.high:
            raise SettingsError("%X is outside %X to %X (hexadecimal)" % (n, q.low, q.high))
        value = "%X" % n
    return value


def attribute(text):
    """-> the video attribute byte in TEXT (one or two hex digits, 01 to FF) as two upper-case hex digits.
    Raises SettingsError."""
    t = text.strip().upper()
    if t.endswith("H"):
        t = t[:-1]
    try:
        n = int(t, 16)
    except ValueError:
        n = 0
    if not 1 <= n <= 255 or len(t) > 2:
        raise SettingsError("the attribute is one or two hex digits, 01 to FF (70 = reverse video, 07 = normal, "
                            "1F = white on blue), not %r" % text.strip())
    return "%02X" % n


def terminal(text):
    """-> the terminal named by TEXT. Raises SettingsError."""
    t = text.strip().upper()
    if t not in TERMINALS:
        raise SettingsError("the terminals are %s, not %r" % (" and ".join(TERMINALS), text.strip()))
    return t


def screen_store(consoles):
    """-> (first paragraph, paragraphs) of the RAM that holds the screens of consoles 7 and up, or None when
    there are 8 consoles or fewer (each has a video page of its own)."""
    if consoles <= 8:
        return None
    paras = (consoles - DIRECT_PAGES) * PAGE_PARAS
    return TOP - paras, paras


def partitions(text):
    """-> [(start, length)] from "2000:1000, 3000:1000". Raises SettingsError."""
    out = []
    for item in [i.strip() for i in text.split(",") if i.strip()]:
        m = re.fullmatch(r"([0-9A-Fa-f]{1,4})\s*:\s*([0-9A-Fa-f]{1,4})", item)
        if not m:
            raise SettingsError("memory partition %r is not start:length in hexadecimal" % item)
        out.append((int(m.group(1), 16), int(m.group(2), 16)))
    if not out:
        raise SettingsError("at least one memory partition is needed")
    end = int(BY_KEY["os_start"].default, 16)
    for start, length in out:
        if not length:
            raise SettingsError("memory partition %X:%X has no length" % (start, length))
        if start < end:
            raise SettingsError("memory partition %X:%X starts below %X: partitions go upwards, do not overlap, "
                                "and start above the operating system's first paragraph" % (start, length, end))
        end = start + length
        if end > TOP:
            raise SettingsError("memory partition %X:%X ends past %X, the end of the 640K" % (start, length, TOP))
    return out


def validate(values, hd):
    """-> (errors, warnings) for a complete set of values."""
    errors, warnings = [], []
    good = {}
    for q in QUESTIONS:
        try:
            good[q.key] = clean(q, values[q.key], hd)
        except SettingsError as e:
            errors.append("%s: %s" % (q.key, e))
    for r in RSPS:
        if values[r].strip().upper() not in ("Y", "N"):
            errors.append("%s: answer Y or N" % r)
    if values["TMP"].strip().upper() == "N":
        errors.append("TMP: must be Y: without it no console has a prompt")
    try:
        terminal(values["terminal"])
    except SettingsError as e:
        errors.append("terminal: %s" % e)
    if values["statusline"].strip().upper() not in ("Y", "N"):
        errors.append("statusline: answer Y or N")
    try:
        attribute(values["statusattr"])
    except SettingsError as e:
        errors.append("statusattr: %s" % e)
    try:
        parts = partitions(values["partitions"])
        if max(length for _, length in parts) < 0x1000:
            warnings.append("no memory partition is 64K (1000) or more: larger programs will not load")
        store = screen_store(int(good["consoles"], 16)) if "consoles" in good else None
        if store:
            for start, length in parts:
                if start + length > store[0]:
                    errors.append("partition %X:%X reaches into the screen store (%X to %X) that %d consoles need; "
                                  "end the partitions at %X or lower" % (start, length, store[0], TOP,
                                                                         int(good["consoles"], 16), store[0]))
                    break
    except SettingsError as e:
        errors.append(str(e))
    if errors:
        return errors, warnings
    n = lambda key: int(good[key], 16)
    if n("character_control_blocks") < n("consoles") + n("printers"):
        errors.append("character_control_blocks: needs at least %X (consoles + printers)"
                      % (n("consoles") + n("printers")))
    for per, total in (("locked_records_per_process", "locked_records_total"),
                       ("open_files_per_process", "open_files_total")):
        if n(per) > n(total):
            errors.append("%s (%X) is more than %s (%X)" % (per, n(per), total, n(total)))
    for key in CAUTION:
        if n(key) < int(BY_KEY[key].default, 16):
            warnings.append("%s: %X is less than the shipped %s; not tried" % (key, n(key), BY_KEY[key].default))
    if n("max_paragraphs_per_process") < 0x1000:
        warnings.append("max_paragraphs_per_process: under 1000 (64K), larger programs will not load")
    if n("printers") > 1:
        warnings.append("printers = 2: COM1 is set up as printer 1; use 1 to leave COM1 to your programs")
    system = drive_letter(good["system_drive"], hd)
    if system != boot_drive(hd):
        warnings.append("system_drive %s: the build puts the commands on %s: only; copy them to %s: or "
                        "they are not found" % (system, boot_drive(hd), system))
    return errors, warnings


def load(path, hd):
    """-> the settings in PATH, with the shipped value for anything it leaves out. Raises SettingsError."""
    ini = configparser.ConfigParser(inline_comment_prefixes=("#", ";"), interpolation=None)
    try:
        with open(path, encoding="utf-8-sig") as f:
            ini.read_file(f)
    except (OSError, configparser.Error, UnicodeDecodeError) as e:
        raise SettingsError("cannot read %s: %s" % (path, e))
    values = defaults()
    known = {"system": {q.key: q.key for q in QUESTIONS}, "memory": {"partitions": "partitions"},
             "resident": {r.lower(): r for r in RSPS}, "xios": {"terminal": "terminal", "statusline": "statusline",
                      "statusattr": "statusattr"}}
    for section in ini.sections():
        if section not in known:
            raise SettingsError("%s: unknown section [%s]" % (path, section))
        for key, value in ini.items(section):
            if key not in known[section]:
                raise SettingsError("%s: unknown setting %r in [%s]" % (path, key, section))
            values[known[section][key]] = value
    errors, _ = validate(values, hd)
    if errors:
        raise SettingsError("%s:\n  %s" % (path, "\n  ".join(errors)))
    return values


def render(values, hd):
    out = ["# MP/M-86 system generation settings for the %s image (docs/sysgen.md)."
           % ("hard-disk" if hd else "floppy"),
           "# Numbers are hexadecimal, as GENSYS reads them. Edit this file, or run",
           "#     python tools/build_pc1640.py %s--gensys" % ("--hd " if hd else ""),
           "# then build the image again. Delete the file to go back to the shipped values.", "", "[system]"]
    for q in QUESTIONS:
        out.append("# %s%s" % (q.prompt, ". " + q.help if q.help else ""))
        if q.fixed:
            out.append("#   cannot be changed: %s" % q.fixed)
        out.append("%s = %s" % (q.key, values[q.key]))
    out += ["", "[memory]", "# Memory partitions: " + PARTITIONS_HELP] + ["# " + n for n in PARTITIONS_NOTE]
    out += ["partitions = %s" % values["partitions"],
            "", "[resident]", "# Resident system processes to include (Y or N). TMP cannot be left out."]
    out += ["%s = %s" % (r, values[r]) for r in RSPS]
    out += ["", "[xios]", "# Settings of this project's XIOS (GENSYS does not ask them).",
            "# The terminal each console starts as: H19 (includes VT52) or VT100 (ANSI). TERM changes it.",
            "terminal = %s" % values["terminal"],
            "# Y keeps the bottom row of every console (row 25) for the status line: programs get 24 rows.",
            "statusline = %s" % values["statusline"],
            "# The video attribute of the status line, in hexadecimal: 70 reverse video, 07 normal, 1F white on blue.",
            "statusattr = %s" % values["statusattr"]]
    return "\n".join(out) + "\n"


def save(path, values, hd):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(render(values, hd))
    os.replace(path + ".tmp", path)


def ask(values, hd, read=input, say=print):
    """Ask every question the way GENSYS does, the current value as the default. -> new values.
    READ(prompt) returns a line; EOFError from it abandons the dialogue."""
    values = dict(values)

    def one(prompt, current, convert):
        while True:
            reply = read("%s (%s) = " % (prompt, current)).strip()
            if not reply:
                return None
            try:
                return convert(reply)
            except SettingsError as e:
                say("  " + str(e))

    say("MP/M-86 System Generation")
    say("All numbers are in hexadecimal, current values in parentheses. Enter keeps a value.")
    while True:
        for q in QUESTIONS:
            if q.fixed:
                values[q.key] = q.default
                say("%s = %s  (fixed: %s)" % (q.prompt, q.default, q.fixed))
                continue
            shown = values[q.key]
            if q.kind == "drive":
                shown = drive_letter(shown, hd)
            if q.key == "character_control_blocks":     # keep the offered value usable
                need = int(values["consoles"], 16) + int(values["printers"], 16)
                if int(values[q.key], 16) < need:
                    values[q.key] = shown = "%X" % need

            def convert(text, q=q):
                value = clean(q, text, hd)
                # choosing the disk being built means "boot", so the file also suits the other image
                return "boot" if q.kind == "drive" and value == boot_drive(hd) else value

            answer = one(q.prompt, shown, convert)
            if answer is not None:
                values[q.key] = answer

        say("Memory Partitions, End List With 'FFFF'  (%s)" % PARTITIONS_HELP)
        old = partitions(values["partitions"])
        new = []

        def number(text):
            if not re.fullmatch(r"[0-9A-Fa-f]{1,4}", text):
                raise SettingsError("%r is not a hexadecimal number" % text)
            return int(text, 16)

        while True:
            have = old[len(new)] if len(new) < len(old) else None
            start = one("    Starting Paragraph", "%X" % have[0] if have else "FFFF", number)
            if start is None:
                start = have[0] if have else 0xFFFF
            if start == 0xFFFF:
                break
            length = one("                Length", "%X" % have[1] if have else "1000", number)
            if length is None:
                length = have[1] if have else 0x1000
            try:
                partitions(", ".join("%X:%X" % p for p in new + [(start, length)]))
            except SettingsError as e:
                say("  " + str(e))
                old = old[:len(new)]            # the old list no longer lines up: offer the end next
                continue
            new.append((start, length))
        values["partitions"] = ", ".join("%X:%X" % p for p in new)

        say("Include Resident System Processes")
        for r in RSPS:
            if r == "TMP":
                values[r] = "Y"
                say("    TMP = Y  (fixed: without it no console has a prompt)")
                continue
            answer = one("    " + r, values[r].upper(), lambda t, r=r: clean(Question("", r, r, "Y", "yn"), t, hd))
            if answer is not None:
                values[r] = answer

        answer = one("Terminal Each Console Starts As, H19 or VT100", values["terminal"].upper(), terminal)
        if answer is not None:
            values["terminal"] = answer

        answer = one("Keep Row 25 For The Status Line, Y or N", values["statusline"].upper(),
                     lambda t: clean(Question("", "statusline", "statusline", "Y", "yn"), t, hd))
        if answer is not None:
            values["statusline"] = answer
        if values["statusline"].strip().upper() == "Y":
            answer = one("Video Attribute Of The Status Line, Hex (70 = Reverse Video)", values["statusattr"], attribute)
            if answer is not None:
                values["statusattr"] = answer

        errors, warnings = validate(values, hd)
        for w in warnings:
            say("warning: " + w)
        if not errors:
            return values
        for e in errors:
            say("error: " + e)
        say("Please go through the questions again; your answers are now the values offered.")
        if not new:
            values["partitions"] = DEFAULT_PARTITIONS


def answers(values, hd):
    """The lines to type into GENSYS."""
    v = ["Y"]                                       # delete the old MPM.SYS
    for q in QUESTIONS:
        value = clean(q, values[q.key], hd)
        v.append(drive_letter(value, hd) if q.kind == "drive" else value)
    for start, length in partitions(values["partitions"]):
        v += ["%X" % start, "%X" % length]
    v.append("FFFF")
    for r in RSPS:
        v.append(values[r].strip().upper())
        if r == "MPMSTAT" and values["statusline"].strip().upper() == "Y":
            v.append("Y")           # STATUS.RSP, which GENSYS asks about between MPMSTAT and TMP (alphabetical)
    return v
