#!/usr/bin/env python3
"""Replace exact text in a file, keeping its line endings (CRLF or LF).

  python tools/edit_text.py FILE EDITS.json

EDITS.json is a list of {"old": "...", "new": "..."}, applied in order. Each "old" must occur exactly once in the
file as it stands at that step (so write enough context to be unique); if any does not, nothing is written. Write
the JSON with the editor tool, not on stdin: the CP/M sources and most docs here are CRLF, and a shell heredoc
changes backslashes and line endings.

From Python: `from edit_text import edit; edit(path, [(old, new), ...])`.
"""
import json
import sys


def edit(path, pairs):
    s = open(path, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for i, (old, new) in enumerate(pairs, 1):
        n = s.count(old)
        if n != 1:
            raise SystemExit("%s: edit %d: the old text occurs %d times, not once: %r" % (path, i, n, old[:80]))
        s = s.replace(old, new)
    open(path, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    edits = json.load(open(sys.argv[2], encoding="utf-8"))
    edit(sys.argv[1], [(e["old"], e["new"]) for e in edits])
    print("%s: %d edit(s) applied" % (sys.argv[1], len(edits)))


if __name__ == "__main__":
    main()
