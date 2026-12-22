# Issue tracker: Gitea issues

Issues live in this repository's Gitea issues: `https://gitea.gideon.home.arpa:8443/sean/MPM-86v2/issues`. Issues 1 to 39 are the original markdown tickets, imported on 2026-12-20 with the same numbers (the files are kept, frozen, in `docs/tickets-archive/`). Older docs, comments and commits that say "ticket 22" mean issue #22.

## Conventions

- State is the issue's open or closed state: done and won't-fix issues are closed, and a closed issue carries the final comment.
- Triage state is a label (`triage-labels.md`): `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`, plus `in-progress`, `on-hold` and `needs-hwtest`. `on-hold` means the work waits on a named future event or action (a new release of a tool, a build that does not exist yet); the issue says which in a comment, and the label comes off when it happens. `needs-hwtest` means a result still has to be confirmed on a real PC (emulators agree, hardware not yet checked); it can go with another status label, and comes off when the owner reports the hardware result.
- Priority is a label: `priority-high`, `priority-normal`, `priority-low`.
- The body is the ticket: what to build, then task boxes (`- [ ]`) that Gitea counts, and a "Blocked by" line. Progress notes and decisions are issue comments, each starting with its date.
- Commits and comments refer to an issue as `#N` (`Refs #N`; `Closes #N` in the commit that finishes it).

## API access

Use the REST API at `https://gitea.gideon.home.arpa:8443/api/v1/repos/sean/MPM-86v2` (`/issues`, `/issues/N/comments`, `/labels`), with the header `Authorization: token <token>`. The token is the owner's personal access token, held by git in Windows Credential Manager under `git:https://sean@gitea.gideon.home.arpa:8443` (the `origin` remote URL has `sean@` so git uses it). `tools/gitea.py` reads it from there, or from the environment variable `GITEA_TOKEN` if set. Never write it to a file, a commit, the memory notes or a log. If it is revoked, the owner creates a new one in Gitea (Settings > Applications) and stores it with `git credential approve`.

## Commands: `tools/gitea.py`

A small script does the calls. It needs no setup: it takes the token from `GITEA_TOKEN` if that is set, and otherwise from the personal access token git already holds for this server (Windows Credential Manager, the same one the pushes use; `GITEA_USER` names another user than `sean`). Write bodies to a file with the editor tool, since the script takes `--body-file`:

```
python tools/gitea.py board                                 open issues grouped by status label
python tools/gitea.py list [--state open|closed|all] [--label NAME]
python tools/gitea.py show N                                the issue and its comments
python tools/gitea.py create TITLE --body-file FILE --label needs-triage priority-low
python tools/gitea.py comment N --body-file FILE
python tools/gitea.py label N --add in-progress --remove needs-triage
python tools/gitea.py newlabel NAME --color RRGGBB --description TEXT   (a label the repository lacks)
python tools/gitea.py close N                               (and reopen N)
```

## When a skill says "publish to the issue tracker"

`tools/gitea.py create`, with the title, a body file and labels. Give each issue a task list for its completion criteria.

## When a skill says "fetch the relevant ticket"

`tools/gitea.py show N`. The user will normally pass the issue number.

## Wayfinding operations

Used by `/wayfinder`. The **map** is an issue; each **child** is an issue that mentions the map.

- **Map**: an issue labelled `map`, with the Notes / Decisions-so-far / Fog body in its description.
- **Child ticket**: an issue with the question in the body and the type (`research`/`prototype`/`grilling`/`task`) as a label (create the `map`, `claimed` and type labels when first needed).
- **Blocking**: a `Blocked by: #N, #N` line near the top (or Gitea's issue dependencies). A ticket is unblocked when every issue it lists is closed.
- **Frontier**: open, unblocked issues without a `claimed` label; first by number wins.
- **Claim**: add the `claimed` label before any work.
- **Resolve**: post the answer as a comment, close the issue, then append a context pointer (gist + issue link) to the map's Decisions-so-far.
