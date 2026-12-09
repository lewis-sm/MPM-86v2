"""The default contents of a disk image, read from a manifest (images/pc1640hd-default.json, docs/image-manifest.md).

A manifest says, for each user area, which files go in and where they come from. tools/build_pc1640.py
--freshbuild FILE builds a clean image from it.

    {"image": "hd",
     "contents": [
       {"user": 0, "name": "MP/M-86 and its utilities", "source": {"type": "build", "what": "system"}},
       {"user": 3, "name": "SuperCalc", "source": {"type": "folder", "path": "build/apps/sc2"}},
       {"user": 5, "name": "from a floppy", "source": {"type": "image", "path": "x.img", "user": 0},
        "files": ["*.CMD"], "shared": []}]}

Sources: "build" (what: "system": MPM.SYS and the programs the build makes, user 0 only), "folder" (path),
"image" (path of a disk image of any format tools/cpmdisk.py reads; user area, default 0).
"files": CP/M-style patterns choosing files from the source (default all). "shared": patterns of the files that
get the read-only and system attributes; left out, a folder's ".shared" file or an image's own attributes decide.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cpmdisk

KEYS = {"user", "name", "source", "files", "shared", "note"}
SOURCE_KEYS = {"build": {"type", "what"}, "folder": {"type", "path"}, "image": {"type", "path", "user"}}
WHAT = ("system",)


class ManifestError(Exception):
    pass


def load(path):
    """-> the manifest (a dict), checked for its shape; ManifestError says everything that is wrong."""
    try:
        m = json.load(open(path, encoding="utf-8"))
    except OSError as e:
        raise ManifestError("cannot read %s: %s" % (path, e))
    except ValueError as e:
        raise ManifestError("%s is not valid JSON: %s" % (path, e))
    errors = []
    if not isinstance(m, dict):
        raise ManifestError("%s: the top level must be an object" % path)
    if m.get("image") not in ("hd", "floppy"):
        errors.append('"image" must be "hd" or "floppy"')
    contents = m.get("contents")
    if not isinstance(contents, list) or not contents:
        errors.append('"contents" must be a list with at least one entry')
        contents = []
    builds = 0
    for i, e in enumerate(contents, 1):
        where = "entry %d" % i
        if not isinstance(e, dict):
            errors.append("%s is not an object" % where)
            continue
        if isinstance(e.get("name"), str) and e["name"]:
            where += " (%s)" % e["name"]
        else:
            errors.append('%s has no "name"' % where)
        for k in sorted(set(e) - KEYS):
            errors.append('%s: unknown key "%s"' % (where, k))
        if not isinstance(e.get("user"), int) or isinstance(e.get("user"), bool) or not 0 <= e["user"] <= 15:
            errors.append('%s: "user" must be a number from 0 to 15' % where)
        for k in ("files", "shared"):
            v = e.get(k)
            if v is not None and not (isinstance(v, list) and all(isinstance(p, str) for p in v)):
                errors.append('%s: "%s" must be a list of patterns' % (where, k))
        s = e.get("source")
        if not isinstance(s, dict) or s.get("type") not in SOURCE_KEYS:
            errors.append('%s: "source" needs a "type" of build, folder or image' % where)
            continue
        for k in sorted(set(s) - SOURCE_KEYS[s["type"]]):
            errors.append('%s: unknown source key "%s"' % (where, k))
        if s["type"] == "build":
            builds += 1
            if s.get("what") not in WHAT:
                errors.append('%s: a build source needs "what": "system"' % where)
            if e.get("user") != 0:
                errors.append("%s: the system goes in user area 0" % where)
        elif not isinstance(s.get("path"), str) or not s["path"]:
            errors.append('%s: the source needs a "path"' % where)
        if s["type"] == "image" and "user" in s and not (isinstance(s["user"], int) and 0 <= s["user"] <= 15):
            errors.append('%s: the image source "user" must be 0 to 15' % where)
    if builds != 1:
        errors.append('exactly one entry must have the source {"type": "build", "what": "system"} (MPM.SYS is in it)')
    if errors:
        raise ManifestError("%s:\n  " % path + "\n  ".join(errors))
    return m


def _pick(names, patterns):
    return [n for n in names if not patterns or any(cpmdisk.matches(n, p) for p in patterns)]


def resolve(manifest, builtin, root):
    """-> [(NAME.EXT, data, user, shared)] for every file the manifest puts on the image.
    BUILTIN is [(name, data, shared)], what the build itself provides for the "build" source."""
    out, errors, seen = [], [], {}
    for e in manifest["contents"]:
        s, user, label = e["source"], e["user"], "user %d (%s)" % (e["user"], e["name"])
        patterns = e.get("files")
        listed = e.get("shared")
        found = []                      # (name, data, shared by the source's own record)
        if s["type"] == "build":
            found = [(n.upper(), d, sh) for n, d, sh in builtin]
        elif s["type"] == "folder":
            folder = s["path"] if os.path.isabs(s["path"]) else os.path.join(root, s["path"])
            if not os.path.isdir(folder):
                errors.append("%s: no folder %s" % (label, s["path"]))
                continue
            listing = os.path.join(folder, ".shared")
            marked = set(open(listing).read().upper().split()) if os.path.exists(listing) else set()
            for n in sorted(os.listdir(folder)):
                p = os.path.join(folder, n)
                if not n.startswith(".") and os.path.isfile(p):
                    found.append((n.upper(), open(p, "rb").read(), n.upper() in marked))
        else:
            path = s["path"] if os.path.isabs(s["path"]) else os.path.join(root, s["path"])
            if not os.path.isfile(path):
                errors.append("%s: no disk image %s" % (label, s["path"]))
                continue
            try:
                vol = cpmdisk.load(path)
            except cpmdisk.DiskError as ex:
                errors.append("%s: %s: %s" % (label, s["path"], ex))
                continue
            src_user = s.get("user", 0)
            for (u, n), ents in sorted(vol.files().items()):
                if u == src_user:
                    found.append((n, vol.read(n, u), bool(ents[0][9] & 0x80 and ents[0][10] & 0x80)))
        chosen = set(_pick([n for n, _, _ in found], patterns))
        if patterns and not chosen:
            errors.append("%s: no file matches %s" % (label, patterns))
        for n, d, sh in found:
            if n not in chosen:
                continue
            try:
                cpmdisk.cpm_name(n)
            except cpmdisk.DiskError as ex:
                errors.append("%s: %s" % (label, ex))
                continue
            shared = sh if listed is None else any(cpmdisk.matches(n, p) for p in listed)
            if (user, n) in seen:
                errors.append("%s: %s is also in %s" % (label, n, seen[(user, n)]))
                continue
            seen[(user, n)] = label
            out.append((n, d, user, shared))
    if errors:
        raise ManifestError("the image manifest cannot be used:\n  " + "\n  ".join(errors))
    return out


def summary(files):
    """A table of user areas: files, shared files and bytes."""
    by = {}
    for n, d, u, sh in files:
        c = by.setdefault(u, [0, 0, 0])
        c[0] += 1
        c[1] += bool(sh)
        c[2] += len(d)
    return ["user %2d: %3d files (%d shared), %4dK" % (u, c[0], c[1], -(-c[2] // 1024)) for u, c in sorted(by.items())]


if __name__ == "__main__":
    for p in sys.argv[1:] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images",
                                           "pc1640hd-default.json")]:
        try:
            load(p)
            print("ok:", p)
        except ManifestError as e:
            sys.exit(str(e))
