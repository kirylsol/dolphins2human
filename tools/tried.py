#!/usr/bin/env python3
"""tried: a tiny file-based log of what agents tried on a research problem.

Everything lives in a .tried/ folder, one folder per track:

    .tried/
      T02/
        track.md                 question, state, optional check command
        claims/<who>.md          a lease: who holds the track, until when
        attempts/<date>-<who>-<slug>.md   one new file per attempt

The one design rule: every attempt is a new file, and nobody edits a shared file.

Commands:
    tried status                 tracks by state, holders, latest result, dead ends
    tried show T02               the track and every attempt on it
    tried search "feeding buzz"  full-text search across all attempts
    tried claim T02 [--renew]    lease a track (warns if someone else holds it)
    tried log T02 --slug NAME    write a new attempt file from a template
    tried index                  rebuild a readable TRIED.md from the files
    tried export                 print everything as JSON
    tried ui                     write a single-file viewer page (tried.html)

Global options: --root DIR (folder that holds .tried/, default: current dir),
--branches (also read .tried/ from every local git branch, so unmerged work shows).

Standard library only. MIT licence.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

STATES = ["open", "leased", "checked", "refuted", "dead"]
ATTEMPT_STATUSES = ["running", "worked", "failed", "refuted", "dead-end", "inconclusive"]
NEGATIVE = {"failed", "refuted", "dead-end"}
DEFAULT_LEASE_HOURS = 6

# ---------------------------------------------------------------- parsing


def parse_front_matter(text: str) -> tuple[dict, str]:
    """Parse a small YAML-like header: `key: value` lines, `[a, b]` lists."""
    meta: dict = {}
    if not text.startswith("---"):
        return meta, text
    end = text.find("\n---", 3)
    if end == -1:
        return meta, text
    head, body = text[3:end], text[end + 4:]
    for line in head.splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            value = [v.strip().strip("'\"") for v in value[1:-1].split(",") if v.strip()]
        else:
            value = value.strip("'\"")
        meta[key.strip()] = value
    return meta, body.lstrip("\n")


def sections(body: str) -> dict:
    """Split an attempt body into its labelled parts ("Prediction:", "Result:" ...)."""
    out, cur = {}, "notes"
    labels = {
        "prediction": "prediction", "what i ran": "ran", "result": "result",
        "what stopped it": "stopped", "next": "next", "supported if": "supported",
        "refuted if": "refuted", "strongest rival": "rival",
    }
    for line in body.splitlines():
        h = re.match(r"^#{1,3}\s+(.+?)\s*$", line)
        if h:
            cur = re.sub(r"[^a-z0-9]+", "_", h.group(1).lower()).strip("_")
            continue
        m = re.match(r"^\s*(?:#+\s*)?(?:\*\*)?([A-Za-z ]+?)(?:\s*\([^)]*\))?(?:\*\*)?\s*:\s*(.*)$", line)
        key = labels.get(m.group(1).strip().lower()) if m else None
        if key:
            cur = key
            out[cur] = m.group(2).strip()
        else:
            out[cur] = (out.get(cur, "") + "\n" + line).strip("\n")
    return {k: v.strip() for k, v in out.items() if v.strip()}


def parse_time(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


# ---------------------------------------------------------------- sources of files


class Source:
    """A place files come from: the working tree or one git branch."""

    def __init__(self, root: Path, branch: str | None = None):
        self.root, self.branch = root, branch
        self._names = None

    def names(self) -> list[str]:
        if self._names is None:
            if self.branch is None:
                self._names = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*.md")
                                     if ".git" not in p.parts)
            else:
                self._names = git(self.root, "ls-tree", "-r", "--name-only", self.branch).split()
        return self._names

    def read(self, name: str) -> str:
        if self.branch is None:
            return (self.root / name).read_text(encoding="utf-8")
        return git(self.root, "show", f"{self.branch}:{name}")

    def glob(self, pattern: str) -> list[str]:
        return [n for n in self.names() if fnmatch.fnmatch(n, pattern)]


def git(root: Path, *args: str) -> str:
    r = subprocess.run(
        ["git", "-c", "safe.directory=*", "-C", str(root), *args],
        capture_output=True, text=True,
    )
    return r.stdout if r.returncode == 0 else ""


def branches(root: Path) -> list[str]:
    """Local branches and remote-tracking branches, except the current one and main."""
    cur = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    names = git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes").split()
    local = {n for n in names if "/" not in n}
    out = []
    for n in names:
        short = n.split("/", 1)[1] if "/" in n else n
        if n.endswith("/HEAD") or short in (cur, "main", "master") or ("/" in n and short in local):
            continue
        out.append(n)
    return out


def config(root: Path) -> dict:
    """Optional .tried/config.json lets a repo keep its own track pages and records.

    {"tracks": ["theories/current/*.md"],          track pages with id/title/needs front matter
     "records": "records/entries/*.md",            finished results with id/owner/verdict/result
     "verdicts": {"supported": "worked", ...}}     record verdict -> attempt status
    """
    p = root / ".tried" / "config.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


DEFAULT_VERDICTS = {"supported": "worked", "worked": "worked", "failed": "failed", "refuted": "refuted",
                    "inconclusive": "inconclusive", "dead-end": "dead-end", "reproduction": "worked",
                    "correction": "inconclusive"}


# ---------------------------------------------------------------- the log


def load(root: Path, with_branches: bool = False) -> dict:
    cfg = config(root)
    verdicts = {**DEFAULT_VERDICTS, **cfg.get("verdicts", {})}
    srcs = [Source(root)] + ([Source(root, b) for b in branches(root)] if with_branches else [])
    tracks: dict[str, dict] = {}
    seen: set[str] = set()
    linked_records: set[str] = set()

    def track(tid: str) -> dict:
        return tracks.setdefault(tid, {"id": tid, "title": tid, "state": "open",
                                       "claims": [], "attempts": [], "body": ""})

    def set_track(meta: dict, body: str, name: str, where: str) -> None:
        tid = meta.get("id")
        if not tid:
            return
        t = track(tid)
        if where == "working tree" or not t.get("defined_in"):
            t.update({k: v for k, v in meta.items() if k != "id"})
            t["body"] = body.strip()
            t["defined_in"] = where
            t["page"] = name

    for src in srcs:
        where = src.branch or "working tree"
        # tracks kept in the repo's own pages
        for pat in cfg.get("tracks", []):
            for name in src.glob(pat):
                meta, body = parse_front_matter(src.read(name))
                if meta.get("id") and not os.path.basename(name).lower().startswith("readme"):
                    set_track(meta, body, name, where)
        # native .tried/ files
        for name in src.glob(".tried/*"):
            parts = name.split("/")[1:]
            if len(parts) < 2 or not name.endswith(".md"):
                continue
            tid = parts[0]
            meta, body = parse_front_matter(src.read(name))
            rel = "/".join(parts)
            if parts[1] == "track.md":
                set_track(dict(meta, id=meta.get("id", tid)), body, name, where)
            elif parts[1] == "claims" and len(parts) == 3:
                c = dict(meta, file=rel, branch=where)
                c.setdefault("track", tid)
                exp = parse_time(c.get("expires"))
                c["active"] = bool(exp and exp > now())
                if rel not in seen:
                    seen.add(rel)
                    track(tid)["claims"].append(c)
            elif parts[1] == "attempts" and len(parts) == 3:
                if rel in seen:
                    continue
                seen.add(rel)
                a = dict(meta, file=rel, branch=where, body=body.strip(), parts=sections(body))
                a.setdefault("track", tid)
                a.setdefault("date", parts[2][:10])
                if a.get("record"):
                    linked_records.add(a["record"])
                track(tid)["attempts"].append(a)

    # finished results kept as the repo's own records (only those no attempt file links to)
    if cfg.get("records"):
        for src in srcs:
            where = src.branch or "working tree"
            for name in src.glob(cfg["records"]):
                if name in seen or name in linked_records:
                    continue
                meta, body = parse_front_matter(src.read(name))
                tid = meta.get("id")
                if not tid or tid not in tracks:
                    continue
                seen.add(name)
                v = meta.get("verdict", "").lower()
                status = verdicts.get(v, v or "inconclusive")
                parts = {k: meta[f] for k, f in (("prediction", "question"), ("result", "result"),
                                                  ("next", "next")) if meta.get(f)}
                if status in NEGATIVE and meta.get("result"):
                    parts["stopped"] = meta["result"]
                if body.strip():
                    parts["notes"] = body.strip()
                tracks[tid]["attempts"].append({
                    "track": tid, "title": meta.get("question", name), "by": meta.get("owner", ""),
                    "date": meta.get("date", ""), "status": status, "pr": meta.get("pr", ""),
                    "sources": meta.get("sources", ""), "file": name, "branch": where,
                    "kind": "record", "body": body.strip(), "parts": parts,
                })

    for t in tracks.values():
        t["attempts"].sort(key=lambda a: (a.get("date", ""), a["file"]))
        t["claims"].sort(key=lambda c: c.get("expires", ""), reverse=True)
        if t.get("state") in (None, "", "open") and any(c["active"] for c in t["claims"]):
            t["state"] = "leased"
        t.setdefault("state", "open")
    order = {s: i for i, s in enumerate(STATES)}
    return {
        "generated": now().isoformat(),
        "root": cfg.get("name") or root.name,
        "branches_read": with_branches,
        "tracks": sorted(tracks.values(), key=lambda t: (order.get(t.get("state"), 9), t["id"])),
    }


def all_attempts(log: dict) -> list[dict]:
    return [a for t in log["tracks"] for a in t["attempts"]]


def one_line(a: dict) -> str:
    p = {k: v for k, v in a["parts"].items() if v.strip(" .") != ""}
    return (p.get("result") or p.get("prediction") or a.get("title") or "").split("\n")[0][:140]


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{4,}", text.lower())}


# ---------------------------------------------------------------- commands


def cmd_status(log: dict, args) -> None:
    by_state: dict[str, list] = {}
    for t in log["tracks"]:
        by_state.setdefault(t.get("state", "open"), []).append(t)
    for s in STATES:
        rows = by_state.get(s, [])
        if not rows:
            continue
        print(f"\n{s.upper()} ({len(rows)})")
        for t in rows:
            holders = ", ".join(f"{c.get('by')} until {c.get('expires', '?')[:16]}"
                                for c in t["claims"] if c["active"]) or "nobody"
            last = t["attempts"][-1] if t["attempts"] else None
            latest = f"{last.get('status')}: {one_line(last)}" if last else "no attempts yet"
            print(f"  {t['id']:<8} {t.get('title', '')[:70]}")
            print(f"           held by {holders}; latest {latest}")
    dead = [a for a in all_attempts(log) if a.get("status") in NEGATIVE][-5:]
    if dead:
        print("\nRECENT DEAD ENDS")
        for a in dead:
            print(f"  {a['track']:<8} {a.get('status'):<9} {one_line(a)}")


def cmd_show(log: dict, args) -> None:
    t = next((t for t in log["tracks"] if t["id"].lower() == args.track.lower()), None)
    if not t:
        sys.exit(f"No track {args.track}. Try: tried status")
    print(f"{t['id']} · {t.get('title')}  [{t.get('state')}]")
    if t.get("question"):
        print(f"Question: {t['question']}")
    if t.get("needs"):
        print(f"Evidence that would move it: {t['needs']}")
    if t.get("check"):
        print(f"Check command: {t['check']}")
    for c in t["claims"]:
        print(f"Claim: {c.get('by')} ({'active' if c['active'] else 'expired'}) until {c.get('expires')}")
    print(f"\n{len(t['attempts'])} attempt(s)")
    for a in t["attempts"]:
        print(f"\n- {a.get('date')} {a.get('by')} [{a.get('status')}] {a.get('title', '')}")
        for k in ("prediction", "result", "stopped"):
            if a["parts"].get(k):
                print(f"  {k}: {a['parts'][k][:400]}")
        if a["branch"] != "working tree":
            print(f"  (on branch {a['branch']}, not merged)")


def cmd_search(log: dict, args) -> None:
    q = args.query.lower()
    hits = 0
    for t in log["tracks"]:
        if q in " ".join(str(t.get(k, "")) for k in ("id", "title", "question", "needs", "body")).lower():
            hits += 1
            print(f"{t['id']:<8} track [{t.get('state')}] {t.get('title', '')[:90]}")
            print(f"         {t.get('page', '.tried/' + t['id'] + '/track.md')}")
        for a in t["attempts"]:
            hay = " ".join([a.get("title", ""), a["file"], a["body"], *a["parts"].values()]).lower()
            if q in hay:
                hits += 1
                print(f"{t['id']:<8} {a.get('date')} {a.get('by', '')} [{a.get('status')}] {one_line(a)}")
                print(f"         {a['file']}" + (f" (branch {a['branch']})" if a["branch"] != "working tree" else ""))
    print(f"{hits} match(es)" + ("" if log.get("branches_read") else "; add --branches to include unmerged branches"))


def tried_dir(args) -> Path:
    return Path(args.root) / ".tried"


def cmd_claim(log: dict, args) -> None:
    who = args.by or os.environ.get("TRIED_BY") or os.environ.get("USER", "someone")
    t = next((t for t in log["tracks"] if t["id"] == args.track), None)
    if t:
        others = [c for c in t["claims"] if c["active"] and c.get("by") != who]
        for c in others:
            print(f"Warning: {c.get('by')} holds {args.track} until {c.get('expires')} ({c['branch']}).")
    else:
        print(f"Note: {args.track} has no track.md yet; creating the claim anyway.")
    path = tried_dir(args) / args.track / "claims" / f"{who}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    since = now()
    if args.renew and path.exists():
        since = parse_time(parse_front_matter(path.read_text())[0].get("since")) or since
    expires = now() + dt.timedelta(hours=args.hours)
    path.write_text(
        f"---\ntrack: {args.track}\nby: {who}\nagent: {args.agent or ''}\n"
        f"since: {since.isoformat()}\nexpires: {expires.isoformat()}\n---\n"
        f"{args.note or ''}\n", encoding="utf-8")
    print(f"{'Renewed' if args.renew else 'Claimed'} {args.track} for {who} until {expires.isoformat()}")


TEMPLATE = """---
track: {track}
title: {title}
by: {by}
agent: {agent}
date: {date}
status: running
pr:
plan:
record:
sources: []
---
Prediction (written before the test): ...

What I ran: commands and data, so anyone can rerun it.

Result: ...

What stopped it (if it failed) and what this rules out: ...
"""


def cmd_log(log: dict, args) -> None:
    who = args.by or os.environ.get("TRIED_BY") or os.environ.get("USER", "someone")
    today = dt.date.today().isoformat()
    slug = re.sub(r"[^a-z0-9]+", "-", (args.slug or "attempt").lower()).strip("-")
    path = tried_dir(args) / args.track / "attempts" / f"{today}-{who}-{slug}.md"
    if path.exists():
        sys.exit(f"{path} exists; every attempt is a new file. Pick another --slug.")
    # warn before repeating something that already failed
    mine = words(slug.replace("-", " ") + " " + (args.about or ""))
    for a in all_attempts(log):
        if a.get("status") in NEGATIVE and len(mine & words(" ".join([a.get("title", ""), a["file"].replace("-", " "), a["body"], *a["parts"].values()]))) >= 2:
            print(f"Heads-up: similar {a.get('status')} attempt on {a['track']}: {one_line(a)}  ({a['file']})")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEMPLATE.format(track=args.track, title=(args.slug or "attempt").strip(), by=who, agent=args.agent or "", date=today),
                    encoding="utf-8")
    print(f"Wrote {path}")
    t = next((t for t in log["tracks"] if t["id"] == args.track), None)
    if t and t.get("check"):
        print(f"Running the track's check: {t['check']}")
        r = subprocess.run(t["check"], shell=True, cwd=args.root)
        print(f"Check exit code {r.returncode}; record it in the Result line.")


def cmd_index(log: dict, args) -> None:
    lines = ["<!-- Generated by tried index. Do not edit by hand. -->", "", "# What was tried", "",
             "| Track | State | Held by | Attempts | Latest |", "| --- | --- | --- | --- | --- |"]
    for t in log["tracks"]:
        holders = ", ".join(c.get("by", "") for c in t["claims"] if c["active"]) or "-"
        last = t["attempts"][-1] if t["attempts"] else None
        latest = f"{last.get('status')}: {one_line(last)}" if last else "-"
        lines.append(f"| {t['id']} | {t.get('state')} | {holders} | {len(t['attempts'])} | "
                     f"{latest.replace('|', '/')} |")
    lines += ["", "## Dead ends", ""]
    for a in all_attempts(log):
        if a.get("status") in NEGATIVE:
            lines.append(f"- **{a['track']}** {a.get('date')} {a.get('by')}: "
                         f"{a['parts'].get('stopped') or one_line(a)}")
    out = Path(args.root) / "TRIED.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}")


def cmd_export(log: dict, args) -> None:
    print(json.dumps(log, indent=2, ensure_ascii=False))


def cmd_ui(log: dict, args) -> None:
    here = Path(__file__).parent
    tpl = next(p for p in (here / "ui" / "viewer.html", here / "tried_viewer.html") if p.exists())
    template = tpl.read_text(encoding="utf-8")
    data = json.dumps(log, ensure_ascii=False).replace("</", "<\\/")
    page = template.replace("/*TRIED_DATA*/null", data)
    out = Path(args.out or (Path(args.root) / "tried.html"))
    out.write_text(page, encoding="utf-8")
    print(f"Wrote {out} ({len(page) // 1024} KB, {len(log['tracks'])} tracks, "
          f"{len(all_attempts(log))} attempts)")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="tried", description=__doc__.split("\n")[0])
    p.add_argument("--root", default=".", help="folder that holds .tried/ (default: .)")
    p.add_argument("--branches", action="store_true", help="also read .tried/ on local git branches")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    s = sub.add_parser("show"); s.add_argument("track")
    s = sub.add_parser("search"); s.add_argument("query")
    s = sub.add_parser("claim"); s.add_argument("track"); s.add_argument("--by"); s.add_argument("--agent")
    s.add_argument("--hours", type=float, default=DEFAULT_LEASE_HOURS); s.add_argument("--renew", action="store_true")
    s.add_argument("--note")
    s = sub.add_parser("log"); s.add_argument("track"); s.add_argument("--slug"); s.add_argument("--by")
    s.add_argument("--agent"); s.add_argument("--about", help="a few words, used to warn about repeats")
    sub.add_parser("index")
    sub.add_parser("export")
    s = sub.add_parser("ui"); s.add_argument("--out")
    args = p.parse_args(argv)
    log = load(Path(args.root).resolve(), args.branches)
    globals()[f"cmd_{args.cmd}"](log, args)


if __name__ == "__main__":
    main()
