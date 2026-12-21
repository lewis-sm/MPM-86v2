"""Real key presses for an 86Box window (tools/test86.py --suite realkeys; Windows only).

The unattended suites type through the XIOS ("AUTOTYPE"), so they never run the keyboard interrupt, the BIOS
scan-code handling or the emulated keyboard controller. This presses the keys in 86Box's own window instead, as
Windows input events with the make scan code (keybd_event): 86Box passes them to the emulated PC XT or AT
keyboard, which the BIOS then reads.

Windows delivers such events to the window that has the focus, and 86Box ignores key messages posted to a window
that does not (tried 2026-12-20: WM_KEYDOWN posted to it and to its child windows, with and without a faked
WM_ACTIVATE, never reached the emulated keyboard). So the 86Box window is brought to the front first, and every key
checks that it is still there: if you switch to another window the keys wait (up to 60 s, bringing the window back
or waiting for your click) and then stop (KeysLost) rather than land in it. Leave the keyboard and mouse alone while
the suite runs (about 4 minutes).

A script is a string: letters, digits and symbols of a US keyboard are pressed as they are; {NAME} is a key
(ENTER, BS, TAB, ESC, SPACE, F1..F12, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN, INS, DEL), with modifiers
before it: {ALT+F2}, {CTRL+X}; {WAIT n} waits n seconds.
"""
import ctypes
import re
import time

SHIFT, CTRL, ALT = 0x2A, 0x1D, 0x38
EXT = 0x100                                     # the key sends E0 first (grey cursor keys and the like)

ROWS = ["1234567890-=", "qwertyuiop[]", "asdfghjkl;'", "zxcvbnm,./"]
START = [0x02, 0x10, 0x1E, 0x2C]
CODE = {}
for row, start in zip(ROWS, START):
    for i, c in enumerate(row):
        CODE[c] = start + i
CODE.update({"`": 0x29, "\\": 0x2B, " ": 0x39})
SHIFTED = dict(zip('!@#$%^&*()_+{}:"<>?~|', list("1234567890") + list("-=[];',./`\\")))      # a shifted symbol -> its key
NAMED = {"ESC": 0x01, "BS": 0x0E, "TAB": 0x0F, "ENTER": 0x1C, "SPACE": 0x39,
         "UP": EXT | 0x48, "LEFT": EXT | 0x4B, "RIGHT": EXT | 0x4D, "DOWN": EXT | 0x50,
         "HOME": EXT | 0x47, "END": EXT | 0x4F, "PGUP": EXT | 0x49, "PGDN": EXT | 0x51, "INS": EXT | 0x52, "DEL": EXT | 0x53}
for n in range(1, 11):
    NAMED["F%d" % n] = 0x3A + n
NAMED.update({"F11": 0x57, "F12": 0x58, "NUMLOCK": 0x45, "CAPS": 0x3A})
MODS = {"SHIFT": SHIFT, "CTRL": CTRL, "ALT": ALT}

KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP, KEYEVENTF_SCANCODE = 1, 2, 8


class KeysLost(Exception):
    """The 86Box window lost the focus: the keys stopped."""


def find_window(pid):
    """The visible top-level window of process PID that has a title (86Box's main window), or None."""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def each(hwnd, _):
        owner = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0 \
                and not user32.GetWindow(hwnd, 4):              # GW_OWNER: not a dialog of another window
            found.append(hwnd)
        return True
    user32.EnumWindows(each, 0)
    return found[0] if found else None


class Keys:
    def __init__(self, hwnd, gap=0.12):
        self.hwnd, self.gap = hwnd, gap
        self.user32 = ctypes.windll.user32

    def focus(self, wait=90):
        """Bring the window to the front; True if it is there. Windows refuses this to a background program in
        some states (the "foreground lock"), so several ways are tried; if all fail it waits up to WAIT seconds
        for you to click the 86Box window."""
        u = self.user32
        here = ctypes.windll.kernel32.GetCurrentThreadId()
        for way in range(4):
            if way == 0:                                        # share input state with the window in front
                front = u.GetWindowThreadProcessId(u.GetForegroundWindow(), None)
                u.AttachThreadInput(here, front, True)
                u.ShowWindow(self.hwnd, 9)
                u.SetForegroundWindow(self.hwnd)
                u.AttachThreadInput(here, front, False)
            elif way == 1:
                u.SwitchToThisWindow(self.hwnd, True)
            elif way == 2:                                      # minimise and restore
                u.ShowWindow(self.hwnd, 6)
                u.ShowWindow(self.hwnd, 9)
                u.SetForegroundWindow(self.hwnd)
            else:                                               # a tap on Alt counts as input from this program
                u.keybd_event(0x12, 0, 0, 0)
                u.keybd_event(0x12, 0, KEYEVENTF_KEYUP, 0)
                u.SetForegroundWindow(self.hwnd)
            time.sleep(0.5)
            if u.GetForegroundWindow() == self.hwnd:
                return True
        print("keys: Windows would not bring 86Box to the front: click its window to start the key presses", flush=True)
        end = time.time() + wait
        while time.time() < end:
            if u.GetForegroundWindow() == self.hwnd:
                time.sleep(1)
                return True
            time.sleep(0.5)
        return False

    def event(self, scan, down):
        """One key event for the make code SCAN (EXT added for an E0 key)."""
        while self.user32.GetForegroundWindow() != self.hwnd:       # nothing is pressed elsewhere; wait for the window
            if not self.focus(wait=60):
                raise KeysLost("the 86Box window lost the focus")
        flags = KEYEVENTF_SCANCODE | (KEYEVENTF_EXTENDEDKEY if scan & EXT else 0) | (0 if down else KEYEVENTF_KEYUP)
        self.user32.keybd_event(0, scan & 0xFF, flags, 0)
        time.sleep(self.gap)

    def press(self, scan, mods=()):
        for m in mods:
            self.event(m, True)
        self.event(scan, True)
        self.event(scan, False)
        for m in reversed(mods):
            self.event(m, False)

    def play(self, script, stop=None):
        """Press SCRIPT (see the module text). Raises KeysLost if the window is not in front."""
        if not self.focus():
            raise KeysLost("could not bring the 86Box window to the front")
        for part in re.split(r"(\{[^}]*\})", script):
            if stop is not None and stop.is_set():
                return
            if part.startswith("{"):
                words = part[1:-1].split()
                if words[0].upper() == "WAIT":
                    if stop is not None:
                        stop.wait(float(words[1]))
                    else:
                        time.sleep(float(words[1]))
                    continue
                *mods, name = words[0].upper().split("+")
                self.press(NAMED[name] if name in NAMED else CODE[name.lower()], [MODS[m] for m in mods])
            else:
                for c in part:
                    if c.isupper() or c in SHIFTED:
                        self.press(CODE[SHIFTED.get(c, c.lower())], [SHIFT])
                    else:
                        self.press(CODE[c])
