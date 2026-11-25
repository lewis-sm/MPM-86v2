#!/usr/bin/env python3
"""Populate (and verify) vendor/ from the manifest tools/vendor.json.

  python tools/fetch.py               fetch everything that can be fetched, verify the rest
  python tools/fetch.py --required    only the items the build needs
  python tools/fetch.py --list        show the state of every item, change nothing
  python tools/fetch.py --only id,id  just those items

Downloads are checked against a SHA-256 recorded in the manifest and rejected on mismatch (TLS
certificates are always verified). Git items are pinned to a commit. Items that cannot be
downloaded automatically (a browser-only site, material the project owner supplies) are listed
with what to obtain and where to put it; the script verifies them once they are in place and
unpacks them. Exit status is 0 when every required item is in place, otherwise 1.

To add a vendor file: add an entry to tools/vendor.json (see its _comment) with the SHA-256 of the
file (`sha256sum`), and, for an archive, the `check` paths that prove it was extracted.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = os.environ.get("MPM_VENDOR") or os.path.join(ROOT, "vendor")   # override: test a fetch into an empty directory
MANIFEST = os.path.join(ROOT, "tools", "vendor.json")
UA = "mpm86-fetch/1.0"


def vp(rel):
    return os.path.join(VENDOR, *rel.split("/"))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def have_all(paths):
    return all(os.path.exists(vp(p)) for p in paths)


def say(item, msg):
    print(f"  {item['id']:24} {msg}")


# ---------------------------------------------------------------- helpers

def download(url, dest, want):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(dest), suffix=".part")
    os.close(fd)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as out:
            shutil.copyfileobj(r, out)
        got = sha256(tmp)
        if got != want:
            raise RuntimeError(f"SHA-256 mismatch for {url}\n      expected {want}\n      got      {got}")
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def extract_zip(zpath, dest):
    os.makedirs(dest, exist_ok=True)
    root = os.path.realpath(dest)
    with zipfile.ZipFile(zpath) as z:
        for m in z.infolist():
            target = os.path.realpath(os.path.join(dest, m.filename))
            if not (target == root or target.startswith(root + os.sep)):
                raise RuntimeError(f"unsafe path in {zpath}: {m.filename}")
        z.extractall(dest)


def git(*args, cwd=None):
    # safe.directory only for this call: vendor/ can sit on a network share owned by another user
    return subprocess.run(["git", "-c", "safe.directory=*", *args], cwd=cwd, capture_output=True, text=True)


def fat12_read(img, name):
    """Contents of NAME from the root directory of a FAT12 floppy image, or None."""
    bps, spc, rsv, nfat, nroot = (int.from_bytes(img[11:13], "little"), img[13], int.from_bytes(img[14:16], "little"),
                                   img[16], int.from_bytes(img[17:19], "little"))
    spf = int.from_bytes(img[22:24], "little")
    root = (rsv + nfat * spf) * bps
    data = root + nroot * 32
    fat = img[rsv * bps:(rsv + spf) * bps]

    def nxt(c):
        o = c * 3 // 2
        v = fat[o] | fat[o + 1] << 8
        return v >> 4 if c & 1 else v & 0xFFF

    want = name.upper()
    for i in range(nroot):
        e = img[root + i * 32:root + i * 32 + 32]
        if e[0] == 0:
            break
        if e[0] == 0xE5 or e[11] & 0x18:
            continue
        nm = e[:8].decode("latin1").strip() + ("." + e[8:11].decode("latin1").strip() if e[8:11].strip() else "")
        if nm.upper() == want:
            c, size = int.from_bytes(e[26:28], "little"), int.from_bytes(e[28:32], "little")
            out = b""
            while 2 <= c < 0xFF0:
                out += img[data + (c - 2) * spc * bps:data + (c - 1) * spc * bps]
                c = nxt(c)
            return out[:size]
    return None


def un7z(archive, dest):
    """Unpack a .7z with bsdtar (Windows 10+, macOS) or 7z/7za/7zr if present."""
    os.makedirs(dest, exist_ok=True)
    for cmd in (["tar", "-xf", archive, "-C", dest], ["bsdtar", "-xf", archive, "-C", dest],
                ["7z", "x", "-y", "-o" + dest, archive], ["7za", "x", "-y", "-o" + dest, archive],
                ["7zr", "x", "-y", "-o" + dest, archive]):
        if shutil.which(cmd[0]) is None:
            continue
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0 and any(os.scandir(dest)):
            return
    raise RuntimeError("cannot unpack .7z: need bsdtar ('tar' on Windows 10+/macOS), 7z, 7za or 7zr")


# ---------------------------------------------------------------- post hooks

def post_plm86_27(item):
    """Intel PLM Compiler 2.7 .7z -> vendor/plm86-27/zip/PLM86.EXE and img/PLM86.LIB"""
    if have_all(item["check"]):
        return
    base = vp("plm86-27")
    work = os.path.join(base, "_unpack")
    shutil.rmtree(work, ignore_errors=True)
    un7z(vp(item["file"]), work)
    zips, imgs = [], []
    for d, _, files in os.walk(work):
        for f in files:
            (zips if f.lower().endswith(".zip") else imgs if f.lower().endswith(".img") else []).append(os.path.join(d, f))
    if not zips or not imgs:
        raise RuntimeError("unexpected contents of the PLM86 archive (no inner .zip and .img)")
    extract_zip(zips[0], os.path.join(base, "zip"))
    lib = fat12_read(open(imgs[0], "rb").read(), "PLM86.LIB")
    if lib is None:
        raise RuntimeError("PLM86.LIB not found on the floppy image in the PLM86 archive")
    os.makedirs(os.path.join(base, "img"), exist_ok=True)
    with open(os.path.join(base, "img", "PLM86.LIB"), "wb") as f:
        f.write(lib)
    shutil.rmtree(work, ignore_errors=True)


def post_cpm86_11(item):
    """TeleDisk image -> raw image"""
    if have_all(item["check"]):
        return
    os.makedirs(vp("cpm86-11"), exist_ok=True)
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "td0_to_img.py"), vp(item["file"]),
                    vp("cpm86-11/cpm86-11.img")], check=True, capture_output=True)


HOOKS = {"plm86_27": post_plm86_27, "cpm86_11": post_cpm86_11}


# ---------------------------------------------------------------- per-kind handling

def do_download(item, dry):
    dest = vp(item["file"])
    ok_file = os.path.exists(dest) and sha256(dest) == item["sha256"]
    if os.path.exists(dest) and not ok_file:
        say(item, "present but SHA-256 differs from the manifest; not using it (delete it to re-fetch)")
        return "bad"
    ex = item.get("extract")
    if ok_file and (not ex or have_all(item.get("check", []))):
        say(item, "ok")
        return "ok"
    if dry:
        say(item, "missing" if not ok_file else "downloaded, not extracted")
        return "missing"
    if not ok_file:
        say(item, "downloading " + item["url"])
        download(item["url"], dest, item["sha256"])
    if ex:
        extract_zip(dest, vp(ex["to"]))
        if not have_all(item.get("check", [])):
            say(item, "extracted, but expected files are missing: " + ", ".join(p for p in item["check"] if not os.path.exists(vp(p))))
            return "bad"
    say(item, "ok (fetched)")
    return "ok"


def do_git(item, dry):
    dest = vp(item["dest"])
    commit = item["commit"]
    if os.path.isdir(os.path.join(dest, ".git")):
        head = git("rev-parse", "HEAD", cwd=dest).stdout.strip()
        if head == commit and have_all(item.get("check", [])):
            say(item, "ok (" + commit[:10] + ")")
            return "ok"
        if dry:
            say(item, f"at {head[:10] or '?'}, manifest pins {commit[:10]}")
            return "missing"
        if git("status", "--porcelain", cwd=dest).stdout.strip():
            say(item, f"has local changes and is at {head[:10]}, not {commit[:10]}; not touching it")
            return "bad"
        git("fetch", "origin", cwd=dest)
        r = git("-c", "advice.detachedHead=false", "checkout", commit, cwd=dest)
    else:
        if dry:
            say(item, "missing")
            return "missing"
        say(item, "cloning " + item["url"])
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        r = git("clone", item["url"], dest)
        if r.returncode == 0:
            r = git("-c", "advice.detachedHead=false", "checkout", commit, cwd=dest)
    if r.returncode != 0:
        say(item, "git failed: " + r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "git failed")
        return "bad"
    ok = have_all(item.get("check", []))
    say(item, "ok (fetched, " + commit[:10] + ")" if ok else "fetched, but expected files are missing")
    return "ok" if ok else "bad"


def do_manual(item, dry):
    path = vp(item["file"])
    if not os.path.exists(path):
        say(item, "MANUAL: " + item["desc"])
        print(f"{'':26} put it at vendor/{item['file']}" + (f"  (page: {item['page']})" if item.get("page") else ""))
        return "missing"
    if sha256(path) != item["sha256"]:
        say(item, f"vendor/{item['file']} has a different SHA-256 than the manifest; not using it")
        return "bad"
    hook = item.get("post")
    if hook and not have_all(item.get("check", [])):
        if dry:
            say(item, "in place, not unpacked")
            return "missing"
        try:
            HOOKS[hook](item)
        except Exception as e:                      # report and carry on with the other items
            say(item, f"unpacking failed: {e}")
            return "bad"
        for rel, want in item.get("check_sha256", {}).items():
            if not os.path.exists(vp(rel)) or sha256(vp(rel)) != want:
                say(item, f"unpacked {rel} does not match the manifest SHA-256")
                return "bad"
        say(item, "ok (unpacked)")
        return "ok"
    say(item, "ok")
    return "ok"


def main():
    ap = argparse.ArgumentParser(description="Populate and verify vendor/ from tools/vendor.json")
    ap.add_argument("--list", action="store_true", help="show the state of every item, change nothing")
    ap.add_argument("--required", action="store_true", help="only the items the build needs")
    ap.add_argument("--only", help="comma-separated item ids")
    a = ap.parse_args()
    items = json.load(open(MANIFEST))["items"]
    if a.only:
        wanted = set(a.only.split(","))
        unknown = wanted - {i["id"] for i in items}
        if unknown:
            sys.exit("unknown item id(s): " + ", ".join(sorted(unknown)))
        items = [i for i in items if i["id"] in wanted]
    elif a.required:
        items = [i for i in items if i["required"]]

    os.makedirs(VENDOR, exist_ok=True)
    result = {}
    for item in items:
        try:
            result[item["id"]] = {"download": do_download, "git": do_git, "manual": do_manual}[item["kind"]](item, a.list)
        except Exception as e:
            say(item, f"FAILED: {e}")
            result[item["id"]] = "bad"
    need = [i for i in items if i["required"] and result[i["id"]] != "ok"]
    other = [i for i in items if not i["required"] and result[i["id"]] != "ok"]
    print()
    if need:
        print("Required items still missing or bad: " + ", ".join(i["id"] for i in need))
    if other:
        print("Optional items not in place: " + ", ".join(i["id"] for i in other))
    if not need:
        print("All required vendor items are in place.")
    sys.exit(1 if need else 0)


if __name__ == "__main__":
    main()
