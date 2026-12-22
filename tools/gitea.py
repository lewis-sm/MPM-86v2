#!/usr/bin/env python3
"""The repository's Gitea issues from the command line (docs/agents/issue-tracker.md).

  python tools/gitea.py list [--state open|closed|all] [--label NAME]     one line for each issue
  python tools/gitea.py board                                           open issues grouped by status label
  python tools/gitea.py show N                                          the issue and its comments
  python tools/gitea.py create TITLE --body-file FILE [--label NAME ...]
  python tools/gitea.py comment N --body-file FILE
  python tools/gitea.py edit N --body-file FILE                         replace the issue's text
  python tools/gitea.py label N [--add NAME ...] [--remove NAME ...]
  python tools/gitea.py newlabel NAME [--color RRGGBB] [--description TEXT]   a label the repository does not have yet
  python tools/gitea.py close N | reopen N

The access token is a personal access token: GITEA_TOKEN if set, else the one git already holds for this
remote (`git credential fill`, the Windows Credential Manager entry the pushes use). It is never read from or
written to a file. GITEA_URL (default https://gitea.gideon.home.arpa:8443/api/v1/repos/sean/MPM-86v2) names
another repository. Bodies come from a file, written with the editor tool, not typed on a command line.
"""
import argparse, functools, json, os, subprocess, sys, urllib.error, urllib.parse, urllib.request

URL = os.environ.get("GITEA_URL", "https://gitea.gideon.home.arpa:8443/api/v1/repos/sean/MPM-86v2")
STATUS = ("needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "in-progress", "on-hold", "needs-hwtest", "wontfix")


@functools.lru_cache(maxsize=None)
def token():
    """GITEA_TOKEN, else the password git holds for this server's user (the one the pushes use)."""
    if os.environ.get("GITEA_TOKEN"):
        return os.environ["GITEA_TOKEN"]
    host = urllib.parse.urlparse(URL).netloc
    ask = "protocol=https\nhost=%s\nusername=%s\n\n" % (host, os.environ.get("GITEA_USER", "sean"))
    got = subprocess.run(["git", "credential", "fill"], input=ask, capture_output=True, text=True,
                         env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never"))
    for l in got.stdout.splitlines():
        if l.startswith("password=") and len(l) > 9:
            return l[9:]
    sys.exit("no token: set GITEA_TOKEN, or store one with git (docs/agents/issue-tracker.md)")


def api(method, path, data=None):
    req = urllib.request.Request(URL + path, method=method, headers={
        "Authorization": "token " + token(), "Content-Type": "application/json"},
        data=json.dumps(data).encode() if data is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as e:
        sys.exit("%s %s: %s %s" % (method, path, e.code, e.read().decode("utf-8", "replace")[:300]))


def pages(path):
    out, n = [], 1
    while True:
        chunk = api("GET", "%s%slimit=50&page=%d" % (path, "&" if "?" in path else "?", n))
        out += chunk
        if len(chunk) < 50:
            return out
        n += 1


def label_ids(names):
    known = {l["name"]: l["id"] for l in pages("/labels")}
    missing = [n for n in names if n not in known]
    if missing:
        sys.exit("no such label: %s (known: %s)" % (", ".join(missing), ", ".join(sorted(known))))
    return [known[n] for n in names]


def line(i):
    return "#%-3d %-6s %-32s %s" % (i["number"], i["state"], ",".join(l["name"] for l in i["labels"]), i["title"])


def issues(state, label=None):
    q = "/issues?type=issues&state=%s" % state + ("&labels=" + label if label else "")
    return sorted(pages(q), key=lambda i: i["number"])


def body_of(a):
    return open(a.body_file, encoding="utf-8").read()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("--state", choices=["open", "closed", "all"], default="open")
    p.add_argument("--label")
    sub.add_parser("board")
    p = sub.add_parser("newlabel")
    p.add_argument("name")
    p.add_argument("--color", default="cccccc")
    p.add_argument("--description", default="")
    for name in ("show", "close", "reopen", "comment", "edit", "label"):
        p = sub.add_parser(name)
        p.add_argument("number", type=int)
        if name in ("comment", "edit"):
            p.add_argument("--body-file", required=True)
        if name == "label":
            p.add_argument("--add", nargs="+", default=[])
            p.add_argument("--remove", nargs="+", default=[])
    p = sub.add_parser("create")
    p.add_argument("title")
    p.add_argument("--body-file", required=True)
    p.add_argument("--label", nargs="+", default=[])
    a = ap.parse_args()

    if a.cmd == "list":
        for i in issues(a.state, a.label):
            print(line(i))
    elif a.cmd == "board":
        found = issues("open")
        for s in STATUS + (None,):
            group = [i for i in found if (s in [l["name"] for l in i["labels"]] if s else not any(l["name"] in STATUS for l in i["labels"]))]
            if group:
                print("%s (%d)" % (s or "no status label", len(group)))
                for i in group:
                    print("  " + line(i))
    elif a.cmd == "newlabel":
        l = api("POST", "/labels", {"name": a.name, "color": "#" + a.color.lstrip("#"), "description": a.description})
        print("created label %s" % l["name"])
    elif a.cmd == "show":
        i = api("GET", "/issues/%d" % a.number)
        print(line(i), "\n\n" + (i["body"] or ""))
        for c in pages("/issues/%d/comments" % a.number):
            print("\n--- comment by %s, %s\n%s" % (c["user"]["login"], c["created_at"][:10], c["body"]))
    elif a.cmd == "create":
        i = api("POST", "/issues", {"title": a.title, "body": body_of(a), "labels": label_ids(a.label)})
        print("created #%d: %s/issues/%d" % (i["number"], URL.replace("/api/v1/repos", ""), i["number"]))
    elif a.cmd == "comment":
        api("POST", "/issues/%d/comments" % a.number, {"body": body_of(a)})
        print("commented on #%d" % a.number)
    elif a.cmd == "edit":
        api("PATCH", "/issues/%d" % a.number, {"body": body_of(a)})
        print("edited #%d" % a.number)
    elif a.cmd == "label":
        if a.add:
            api("POST", "/issues/%d/labels" % a.number, {"labels": label_ids(a.add)})
        for lid in label_ids(a.remove):
            api("DELETE", "/issues/%d/labels/%d" % (a.number, lid))
        print(line(api("GET", "/issues/%d" % a.number)))
    else:
        api("PATCH", "/issues/%d" % a.number, {"state": "closed" if a.cmd == "close" else "open"})
        print("#%d %s" % (a.number, "closed" if a.cmd == "close" else "reopened"))


if __name__ == "__main__":
    main()
