#!/usr/bin/env python3
"""Copies the pages of a PCP export archive into Slite as notes.

It reads an archive (SPEC section 8.2), keeps the pages you choose, and for
each one creates or updates a Slite note through Slite's public API. What
Slite has no field for (who wrote a page, who approved it and when, where it
came from) is written into the note as a short provenance list, so it
survives the move and can be read by people and by agents.

Without --apply it only prints what it would do and needs no API key.

Usage:
    python3 pcp_to_slite.py ARCHIVE [--apply] [options]

See README.md in this folder for the mapping and the options.
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

import yaml

API = "https://api.slite.com/v1"
BODY_LIMIT = 1_000_000  # Slite refuses request bodies over 1 MB
MARK = "Provenance (imported from PCP)"
FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?(.*)\Z", re.S)


class CoreLoader(yaml.SafeLoader):
    """SafeLoader that leaves timestamps as the text the archive wrote."""


CoreLoader.yaml_implicit_resolvers = {
    ch: [(tag, rx) for tag, rx in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for ch, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


class SliteError(Exception):
    def __init__(self, status, body):
        self.status = status
        self.body = body
        super().__init__(f"Slite answered {status}: {body[:300]}")


class Slite:
    """The few calls the importer needs. Retries on 429 and on 5xx."""

    def __init__(self, key, base=API, auth="both", retries=5, pause=0.0):
        self.base = base.rstrip("/")
        self.retries = retries
        self.pause = pause
        self.headers = {"Content-Type": "application/json", "Accept": "application/json",
                        "User-Agent": "pcp-to-slite"}
        # Slite's guide shows x-slite-api-key and its OpenAPI file says bearer.
        if auth in ("both", "x-slite-api-key"):
            self.headers["x-slite-api-key"] = key
        if auth in ("both", "bearer"):
            self.headers["Authorization"] = "Bearer " + key

    def call(self, method, path, body=None, query=None):
        url = self.base + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = None if body is None else json.dumps(body).encode()
        if data is not None and len(data) > BODY_LIMIT:
            raise SliteError(413, "request body over 1 MB, not sent")
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(url, data=data, method=method, headers=self.headers)
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    raw = resp.read().decode()
                    if self.pause:
                        time.sleep(self.pause)
                    return json.loads(raw) if raw.strip() else {}
            except urllib.error.HTTPError as err:
                text = err.read().decode(errors="replace")
                err.close()
                if (err.code == 429 or err.code >= 500) and attempt < self.retries:
                    wait = err.headers.get("Retry-After", "")
                    time.sleep(float(wait) if wait.isdigit() else min(2 ** attempt, 30))
                    continue
                raise SliteError(err.code, text) from None

    def me(self):
        return self.call("GET", "/me")

    def create(self, title, markdown, parent=None):
        body = {"title": title, "markdown": markdown}
        if parent:
            body["parentNoteId"] = parent
        return self.call("POST", "/notes", body)

    def update(self, note_id, title, markdown):
        return self.call("PUT", f"/notes/{note_id}", {"title": title, "markdown": markdown})

    def find_user(self, email):
        found = self.call("GET", "/users", query={"query": email})
        for user in found.get("users", []):
            if (user.get("email") or "").lower() == email.lower():
                return user.get("id")
        return None

    def set_owner(self, note_id, user_id):
        return self.call("PUT", f"/notes/{note_id}/owner", {"userId": user_id})

    def verify(self, note_id, until):
        return self.call("PUT", f"/notes/{note_id}/verify", {"until": until})


# ---------------------------------------------------------------- the archive

def open_archive(path, stack):
    """Returns the archive's root folder; unpacks a zip or tar file first."""
    path = pathlib.Path(path)
    if path.is_dir():
        return path
    here = pathlib.Path(__file__).resolve().parent
    sys.path.insert(0, str(here.parent.parent / "conformance"))
    try:
        from pcp_conformance.archive import unpack
    except ImportError as err:
        raise SystemExit(f"To read an archive file, install the suite's requirements "
                         f"(conformance/requirements.txt), or unpack it and pass the folder. ({err})")
    tmp = tempfile.TemporaryDirectory()
    stack.append(tmp)
    root = pathlib.Path(tmp.name)
    unpack(path, root)
    return root


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_pages(root, memory_dir):
    """Yields (page path, frontmatter, body) for readable pages and
    (page path, None, reason) for files it cannot read."""
    base = root / memory_dir
    for file in sorted(base.rglob("*")):
        if not file.is_file():
            continue
        rel = file.relative_to(base).as_posix()
        if rel.endswith(".md.jwe"):
            yield rel[:-len(".md.jwe")], None, "encrypted"
            continue
        if not rel.endswith(".md"):
            continue
        match = FRONTMATTER.match(file.read_text(encoding="utf-8"))
        if not match:
            yield rel[:-3], None, "no frontmatter"
            continue
        try:
            fm = yaml.load(match.group(1), Loader=CoreLoader) or {}
        except yaml.YAMLError:
            yield rel[:-3], None, "frontmatter is not valid YAML"
            continue
        if not isinstance(fm, dict):
            yield rel[:-3], None, "frontmatter is not a mapping"
            continue
        yield rel[:-3], fm, match.group(2)


# ------------------------------------------------------------------ selection

def review_state(fm):
    review = fm.get("review")
    return review.get("state") if isinstance(review, dict) else None


def skip_reason(fm, opts, now):
    state = review_state(fm)
    if state and state not in opts.states:
        return f"review state is {state}"
    if fm.get("sensitivity") == "sensitive" and not opts.include_sensitive:
        return "sensitive"
    if opts.partitions and fm.get("partition", "default") not in opts.partitions:
        return "partition not chosen"
    expires = fm.get("expires")
    if expires and not opts.include_expired and str(expires) < now:
        return "expired"
    if fm.get("superseded_by") and not opts.include_superseded:
        return "superseded"
    return None


# ------------------------------------------------------------------- the note

def text(value):
    """Frontmatter values are data from someone else's archive: keep them on
    one line and out of Markdown's way."""
    out = re.sub(r"\s+", " ", str(value)).strip()
    return re.sub(r"([\\`*_\[\]<>|])", r"\\\1", out)


def who(principal, names):
    if not principal:
        return "unknown"
    name = names.get(principal)
    return f"{text(name)} ({text(principal)})" if name else text(principal)


def stamp(value):
    return text(value) if value else "time not recorded"


def provenance(page, fm, names, manifest):
    """The list written at the end of each note."""
    lines = []
    source = fm.get("source") if isinstance(fm.get("source"), dict) else {}
    review = fm.get("review") if isinstance(fm.get("review"), dict) else {}
    generated = review.get("generated") if isinstance(review.get("generated"), dict) else {}
    author = source.get("principal") or generated.get("by")
    written = f"Written by: {who(author, names)}"
    extra = [f"{k}: {text(source[k])}" for k in ("origin", "basis", "client") if source.get(k)]
    if extra:
        written += " (" + ", ".join(extra) + ")"
    written += f", {stamp(fm.get('recorded_at') or generated.get('at'))}"
    lines.append(written)
    state = review.get("state")
    if state:
        lines.append(f"Review state: {text(state)}")
    for entry in review.get("verified") or []:
        if isinstance(entry, dict):
            lines.append(f"Approved by: {who(entry.get('by'), names)}, {stamp(entry.get('at'))}")
    rejected = review.get("rejected")
    if isinstance(rejected, dict):
        lines.append(f"Rejected by: {who(rejected.get('by'), names)}, {stamp(rejected.get('at'))}")
    if fm.get("updated"):
        lines.append(f"Last changed: {text(fm['updated'])}")
    where = f"PCP page: {text(page)}"
    if fm.get("id"):
        where += f" (id {text(fm['id'])})"
    where += f", partition {text(fm.get('partition', 'default'))}"
    lines.append(where)
    for key, label in (("type", "Type"), ("lifecycle", "Lifecycle"), ("sensitivity", "Sensitivity"),
                       ("valid_until", "Valid until"), ("expires", "Expires"),
                       ("supersedes", "Replaces"),
                       ("superseded_by", "Replaced by")):
        if fm.get(key):
            lines.append(f"{label}: {text(fm[key])}")
    for key, label in (("also_in", "Also in"), ("derived_from", "Derived from")):
        if isinstance(fm.get(key), list) and fm[key]:
            lines.append(f"{label}: " + ", ".join(text(p) for p in fm[key]))
    context = manifest.get("context") if isinstance(manifest.get("context"), dict) else {}
    origin = context.get("handle") or context.get("controller") or "a PCP context"
    lines.append(f"Archive: {text(origin)}, exported {stamp(manifest.get('exported_at'))}")
    return "\n\n---\n\n**" + MARK + "**\n\n" + "\n".join("- " + line for line in lines) + "\n"


def title_of(page, fm):
    title = re.sub(r"\s+", " ", str(fm.get("title") or "")).strip()
    return title or page.rsplit("/", 1)[-1].replace("-", " ").capitalize()


def digest(title, markdown):
    return hashlib.sha256((title + "\0" + markdown).encode()).hexdigest()


# ------------------------------------------------------------------- the run

def load_state(path):
    if path.exists():
        return read_json(path)
    return {"notes": {}, "folders": {}, "root": None}


def save_state(path, state):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def run(opts, out=sys.stdout):
    stack = []
    try:
        return _run(opts, out, stack)
    finally:
        for tmp in stack:
            tmp.cleanup()


def _run(opts, out, stack):
    root = open_archive(opts.archive, stack)
    manifest = read_json(root / "manifest.json")
    memory_dir = (manifest.get("memory") or {}).get("path", "memory/")
    context_file = (manifest.get("context") or {}).get("path", "context.json")
    context = read_json(root / context_file) if (root / context_file).exists() else {}
    names = {p["id"]: p["display_name"] for p in context.get("principals", [])
             if isinstance(p, dict) and p.get("id") and p.get("display_name")}
    principal_map = read_json(pathlib.Path(opts.principal_map)) if opts.principal_map else {}
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    report = {"archive": str(opts.archive), "pcp_version": manifest.get("pcp_version"),
              "applied": bool(opts.apply), "created": [], "updated": [], "unchanged": [],
              "skipped": [], "failed": [], "owners_set": 0, "verified": 0,
              "not_carried": {
                  "revisions": len((manifest.get("memory") or {}).get("revisions") or []),
                  "audit_entries": (manifest.get("audit") or {}).get("entries", 0),
                  "note": "Earlier revisions, the audit log, the profile, connections, "
                          "extension data and the access list stay in the archive."}}

    chosen = []
    for page, fm, rest in read_pages(root, memory_dir):
        if fm is None:
            report["skipped"].append({"page": page, "reason": rest})
            continue
        reason = skip_reason(fm, opts, now)
        if reason:
            report["skipped"].append({"page": page, "reason": reason})
            continue
        title = title_of(page, fm)
        markdown = rest.rstrip() + provenance(page, fm, names, manifest)
        chosen.append((page, fm, title, markdown))

    slite = None
    state_path = pathlib.Path(opts.state)
    state = load_state(state_path) if opts.apply else {"notes": {}, "folders": {}, "root": None}
    if opts.apply:
        key = os.environ.get("SLITE_API_KEY", "")
        if not key:
            raise SystemExit("Set SLITE_API_KEY to a Slite API key (Settings, API) to use --apply.")
        slite = Slite(key, base=opts.api, auth=opts.auth, pause=opts.pause)
        slite.me()  # fails here, before any write, when the key is wrong

    users = {}

    def user_for(principal):
        email = principal_map.get(principal)
        if not email:
            return None
        if email not in users:
            users[email] = slite.find_user(email)
        return users[email]

    def folder(parts):
        """The note that stands for a folder of the archive; made on first use."""
        key = "/".join(parts)
        if key in state["folders"]:
            return state["folders"][key]
        if not parts:
            if not state["root"]:
                ctx = manifest.get("context") or {}
                label = names.get(ctx.get("controller")) or ctx.get("handle") or "PCP context"
                body = (f"Pages imported from a PCP archive of {text(label)}, "
                        f"exported {stamp(manifest.get('exported_at'))}.\n")
                made = slite.create(opts.root_title or f"{label} (from PCP)", body, opts.parent)
                state["root"] = made["id"]
                save_state(state_path, state)
            return state["root"]
        above = folder(parts[:-1])
        made = slite.create(parts[-1], "", above)
        state["folders"][key] = made["id"]
        save_state(state_path, state)
        return made["id"]

    for page, fm, title, markdown in chosen:
        key = str(fm.get("id") or page)
        mark = digest(title, markdown)
        known = state["notes"].get(key)
        entry = {"page": page, "title": title}
        if not opts.apply:
            report["created"].append(entry)
            continue
        try:
            if known and known.get("hash") == mark:
                report["unchanged"].append({**entry, "note": known["note"]})
                continue
            if known:
                note = slite.update(known["note"], title, markdown)
                note_id = known["note"]
                report["updated"].append({**entry, "note": note_id, "url": note.get("url")})
            else:
                parts = page.split("/")[:-1]
                note = slite.create(title, markdown, folder(parts))
                note_id = note["id"]
                report["created"].append({**entry, "note": note_id, "url": note.get("url")})
            state["notes"][key] = {"note": note_id, "hash": mark, "page": page}
            save_state(state_path, state)
            source = fm.get("source") if isinstance(fm.get("source"), dict) else {}
            owner = user_for(source.get("principal")) if principal_map else None
            if owner:
                slite.set_owner(note_id, owner)
                report["owners_set"] += 1
            if opts.verify_until and review_state(fm) == "approved":
                slite.verify(note_id, opts.verify_until)
                report["verified"] += 1
        except SliteError as err:
            report["failed"].append({**entry, "status": err.status, "error": err.body[:300]})
            if err.status in (401, 403):
                break

    summary(report, out)
    if opts.report:
        pathlib.Path(opts.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def summary(report, out):
    verb = "Created" if report["applied"] else "Would create"
    print(f"{verb}: {len(report['created'])}", file=out)
    if report["applied"]:
        print(f"Updated: {len(report['updated'])}   Unchanged: {len(report['unchanged'])}   "
              f"Owners set: {report['owners_set']}   Verified: {report['verified']}", file=out)
    else:
        for entry in report["created"]:
            print(f"  + {entry['page']}  ->  {entry['title']}", file=out)
    reasons = {}
    for entry in report["skipped"]:
        reasons.setdefault(entry["reason"], []).append(entry["page"])
    print(f"Skipped: {len(report['skipped'])}", file=out)
    for reason, pages in sorted(reasons.items()):
        print(f"  - {reason}: {', '.join(pages)}", file=out)
    for entry in report["failed"]:
        print(f"FAILED {entry['page']}: {entry['status']} {entry['error']}", file=out)
    left = report["not_carried"]
    print(f"Left in the archive: {left['revisions']} earlier revisions, "
          f"{left['audit_entries']} audit entries.", file=out)
    if not report["applied"]:
        print("Nothing was sent to Slite. Add --apply to do it.", file=out)


def parser():
    p = argparse.ArgumentParser(description="Copy the pages of a PCP export archive into Slite.")
    p.add_argument("archive", help="an unpacked archive folder, or a zip or tar file")
    p.add_argument("--apply", action="store_true", help="write to Slite (needs SLITE_API_KEY)")
    p.add_argument("--parent", help="id of the Slite note or channel to import under")
    p.add_argument("--root-title", help="title of the note that holds the import")
    p.add_argument("--partition", dest="partitions", action="append", default=[],
                   help="import only this partition; repeat for several")
    p.add_argument("--states", default="approved",
                   type=lambda s: {x.strip() for x in s.split(",") if x.strip()},
                   help="review states to import, comma separated (default: approved). "
                        "Pages with no review block are always imported.")
    p.add_argument("--include-sensitive", action="store_true")
    p.add_argument("--include-expired", action="store_true")
    p.add_argument("--include-superseded", action="store_true")
    p.add_argument("--principal-map", help="JSON file: PCP principal id to Slite email, to set owners")
    p.add_argument("--verify-until", help="mark approved pages verified in Slite until this date")
    p.add_argument("--state", default="pcp-to-slite.state.json",
                   help="file that remembers which note each page became")
    p.add_argument("--report", help="write the full result here as JSON")
    p.add_argument("--api", default=API, help=argparse.SUPPRESS)
    p.add_argument("--auth", default="both", choices=["both", "bearer", "x-slite-api-key"],
                   help="which header carries the key (default: both)")
    p.add_argument("--pause", type=float, default=0.2, help="seconds between calls")
    return p


def main(argv=None):
    opts = parser().parse_args(argv)
    report = run(opts)
    return 1 if report["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
