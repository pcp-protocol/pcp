"""The change feed, memory_changes (SPEC §5.8, §6.2, §6.3, §6.7 item 9), new in v0.4.

A context that declares the `changes` feature offers memory_changes. The
checks follow the feed the way a client that keeps its own copy does: sync
from the start, keep `next_cursor`, write, and ask what changed.

Removals are made with PCP tools alone where that is possible: a page that
becomes sensitive leaves the reach of a token without memory.sensitive:read,
a page moved to another partition leaves the reach of a principal who cannot
read that partition, and a page given a past `expires` is gone for everyone.
A real deletion and a cursor that expired need a test hook (--changes-hook);
the reference server offers one in --test-mode (conformance/README.md). A
cursor the server never issued needs none.

SPEC §5.8 item 2 fixes the shape of a change, as the draft schemas of v0.4
do: one JSON object, which is a removal when it has `reason` (and then has
`id`, `partition`, `changed_at` and `reason`, nothing else) and a page when
it has `path` (the summary memory_list returns, with `changed_at` beside its
other members). The suite accepts no other shape: a change nested under a
member of its own, or one with both `reason` and `path`, is neither.
"""
import base64
import binascii
import json
import secrets

from ..registry import Skip, check
from . import connections as conn
from . import further, team
from .memory import RFC3339_Z, _full

REASONS = ("deleted", "erased", "expired")
REMOVAL_MEMBERS = {"id", "partition", "changed_at", "reason"}
PAST = "2001-01-01T00:00:00Z"


def _norm(ch):
    """A change as the suite reads it: kind is "page", "removal" or None."""
    if not isinstance(ch, dict) or ("reason" in ch) == ("path" in ch):
        return {"kind": None, "raw": ch}
    if "reason" in ch:
        return {"kind": "removal", "id": ch.get("id"), "partition": ch.get("partition"),
                "changed_at": ch.get("changed_at"), "reason": ch.get("reason"), "raw": ch}
    if isinstance(ch["path"], str):
        return {"kind": "page", "id": ch.get("id"), "path": ch["path"], "changed_at": ch.get("changed_at"),
                "summary": {k: v for k, v in ch.items() if k != "changed_at"}, "raw": ch}
    return {"kind": None, "raw": ch}


class Feed:
    """What a run of memory_changes calls returned, from one cursor until has_more is false."""

    def __init__(self):
        self.changes, self.results, self.cursors, self.sizes = [], [], [], []
        self.cursor, self.error = None, None

    def blob(self):
        return json.dumps(self.results)

    def pages(self):
        return [x for x in self.changes if x["kind"] == "page"]

    def removals(self):
        return {x["id"]: x for x in self.changes if x["kind"] == "removal"}

    def why(self):
        r = self.error
        return f"memory_changes failed: {r.error_code() or r.rpc_error or r.error or r.http_status}"


def _walk(c, cursor=None, limit=None):
    feed = Feed()
    feed.cursor = cursor
    for _ in range(400):
        args = {}
        if cursor is not None:
            args["cursor"] = cursor
        if limit is not None:
            args["limit"] = limit
        r = c.call("memory_changes", args)
        sc = r.structured()
        if r.result is None or r.is_tool_error() or not isinstance(sc, dict):
            feed.error = r
            break
        feed.results.append(sc)
        items = sc.get("changes") if isinstance(sc.get("changes"), list) else []
        feed.sizes.append(len(items))
        feed.changes += [_norm(x) for x in items]
        nxt = sc.get("next_cursor")
        if isinstance(nxt, str) and nxt:
            cursor = feed.cursor = nxt
            feed.cursors.append(nxt)
        if sc.get("has_more") is not True or not isinstance(nxt, str) or not nxt:
            break
    return feed


def _uses(t, rec, ids):
    """False, with every id marked not applicable, when the context has no change feed."""
    if "changes" in t.features():
        return True
    for rid in ids:
        rec.na(rid, "the context does not declare the changes feature")
    return False


def _tip(c, rec, ids):
    """A sync from the start. None, with every id failed, when memory_changes does not answer."""
    feed = _walk(c)
    if feed.error is None and feed.cursor:
        return feed
    why = feed.why() if feed.error is not None else "memory_changes returned no next_cursor"
    for rid in ids:
        rec.fail(rid, why)
    return None


def _put(c, path, body, **fm):
    """Writes a page that takes effect at once; returns its id, when the server says it."""
    fm.setdefault("title", path.rsplit("/", 1)[-1])
    r = c.call("memory_write", {"path": path, "body": body, "frontmatter": fm})
    sc = r.structured() or {}
    if r.result is None or r.is_tool_error():
        raise Skip(f"could not write {path.rsplit('/', 1)[-1]}: {r.error_code() or r.rpc_error or r.http_status}")
    if sc.get("applied") is False:
        raise Skip("the first principal's writes become proposals here; the feed checks need writes that apply")
    return sc.get("id")


def _id_of(c, path, known=None):
    if known:
        return known
    fm = (c.call("memory_read", {"path": path}).structured() or {}).get("frontmatter") or {}
    return fm.get("id")


def _hook(t):
    """The change-feed test hook, as a function of (op, **fields). Raises Skip when there is none."""
    url = t.opts.changes_hook
    if not url:
        raise Skip("needs --changes-hook, a test hook that deletes a page and expires cursors")

    def call(op, **kw):
        r = t.http.post(url, json_body={"op": op, **kw})
        if r.status != 200:
            raise Skip(f"the changes hook refused {op}: HTTP {r.status} {r.text[:160]}")
        return r
    return call


def _decodings(s):
    """A cursor as text, and as what it decodes to in base64 or hex."""
    out = [s]
    for raw in (s, s.split("_", 1)[-1], s.split(".", 1)[-1]):
        for decode in (lambda x: base64.urlsafe_b64decode(x + "=" * (-len(x) % 4)), bytes.fromhex):
            try:
                out.append(decode(raw).decode("utf-8", "replace"))
            except (ValueError, binascii.Error):
                pass
    return out


@check("TOOL-21", "TOOL-22", "MEM-25", tools=("memory_changes",))
def change_feed_offered(t, rec):
    tok = t.any_token()
    c = t.mcp(tok)
    _, tools = c.list_tools()
    listed = "memory_changes" in {x.get("name") for x in tools or []}
    if "changes" not in t.features():
        rec.na("TOOL-21", "the context does not declare the changes feature")
        rec.na("MEM-25", "the context does not declare the changes feature")
        if listed:
            rec.fail("TOOL-22", "the context does not declare the changes feature, and tools/list has memory_changes")
            return
        r = c.call("memory_changes", {})
        rec.expect("TOOL-22", r.result is None and bool(r.rpc_error),
                   "memory_changes is not listed, but a call to it was not answered as a call to an unknown tool "
                   f"({r.error_code() or ('a result' if r.result is not None else f'HTTP {r.http_status}')})",
                   "memory_changes is not listed, and a call to it is answered as for an unknown tool")
        return
    rec.na("TOOL-22", "the context declares the changes feature")
    rec.expect("TOOL-21", listed, f"the context declares changes, but tools/list has no memory_changes "
               f"(the token holds {sorted(t.granted(tok))})", "memory_changes is listed")
    if "memory:read" not in t.granted(tok) and t.granted(tok):
        rec.skip("MEM-25", "the token lacks memory:read")
        return
    r = c.call("memory_changes", {"limit": 1})
    sc = r.structured()
    if r.result is None or r.is_tool_error() or not isinstance(sc, dict):
        rec.fail("MEM-25", f"memory_changes failed: {r.error_code() or r.rpc_error or r.error or r.http_status}")
        return
    problems = []
    if not isinstance(sc.get("changes"), list):
        problems.append("changes is not an array")
    if not isinstance(sc.get("next_cursor"), str) or not sc.get("next_cursor"):
        problems.append("no next_cursor")
    if not isinstance(sc.get("has_more"), bool):
        problems.append("has_more is not a boolean")
    rec.expect("MEM-25", not problems, "; ".join(problems), "changes, next_cursor and has_more are there")


@check("MEM-26", "MEM-27", "MEM-28", "MEM-29", "MEM-31", "MEM-39", "MEM-40", "MEM-41",
       tools=("memory_changes", "memory_write", "memory_list"), writes=True)
def change_feed_order(t, rec):
    ids = ("MEM-26", "MEM-27", "MEM-28", "MEM-29", "MEM-31", "MEM-39", "MEM-40", "MEM-41")
    if not _uses(t, rec, ids):
        return
    t.need_writes()
    c = t.mcp(t.token(["memory:read", "memory:write", "audit:read"]))
    start = _tip(c, rec, ids)
    if start is None:
        return
    canary = t.canary("feed")
    tag = canary[-6:]
    a, b, d = (t.test_path(f"feed-{x}-{tag}") for x in "abc")
    title = f"Feed title {canary}"
    _put(c, a, f"Feed a {canary}", title=title)
    _put(c, b, f"Feed b {canary}", title=title, lifecycle="stale")
    _put(c, d, f"Feed c {canary}", title=title, lifecycle="archived")
    # Calls that write audit entries and no page: they add nothing to the feed (SPEC §5.8 item 7).
    c.call("memory_search", {"query": canary})
    c.call("audit_list", {"since": t.started, "limit": 5})
    step = _walk(c, start.cursor, limit=1)
    mine = [x for x in step.pages() if x["path"] in (a, b, d)]
    order = list(dict.fromkeys(x["path"] for x in mine))
    problems = []
    if step.error is not None:
        problems.append(step.why())
    if order != [a, b, d]:
        got = [p.rsplit("/", 1)[-1].split("-")[1] for p in order]
        problems.append(f"pages written in the order a, b, c came back as {got or 'nothing'}")
    if any(not isinstance(x.get("changed_at"), str) for x in step.changes if x["kind"]):
        problems.append("a change has no changed_at")
    # Only the test pages: a removal that has no commit has no defined place (SPEC §5.8 item 10).
    stamps = [x.get("changed_at") for x in mine]
    if all(isinstance(s, str) for s in stamps) and stamps != sorted(stamps):
        problems.append("changed_at goes backwards along the pages written in order")
    _put(c, a, f"Feed a, second version {canary}", title=title)
    again = _walk(c, step.cursor)
    if again.error is not None:
        problems.append(again.why())
    elif a not in [x["path"] for x in again.pages()]:
        problems.append("a page written after a cursor was issued is not listed by the call that passes that cursor")
    rec.expect("MEM-28", not problems, "; ".join(problems),
               f"three pages came back in the order they were written, over {len(step.sizes)} calls with limit 1, "
               "and a later write was listed after the cursor")

    odd = [x["raw"] for x in step.changes + again.changes if x["kind"] is None]
    rec.expect("MEM-39", not odd, f"the feed lists something that is neither a page nor a removal: {json.dumps(odd[:1])[:160]}",
               "after calls that wrote only audit entries the feed held pages and removals, nothing else "
               "(profile and extension data need a person to check)")

    lst = c.call("memory_list", {"prefix": t.test_path("feed-"), "include_archived": True, "limit": 100})
    listed = {x.get("path"): x for x in (lst.structured() or {}).get("pages") or []}
    latest = {x["path"]: x for x in step.pages() + again.pages()}
    problems = []
    if odd:
        problems.append("a change is neither a page summary with changed_at beside its members nor a removal "
                        f"(SPEC §5.8 item 2): {json.dumps(odd[0])[:120]}")
    if a not in listed:
        problems.append("memory_list does not return the test page, so there is nothing to compare")
    for path in (a, b, d):
        ch, want = latest.get(path), listed.get(path)
        if ch is None or want is None:
            continue
        name = path.rsplit("/", 1)[-1]
        diff = sorted(k for k, v in want.items() if ch["summary"].get(k) != v)
        if diff:
            problems.append(f"{name}: the feed's summary differs from memory_list in {diff}")
        if not isinstance(ch.get("changed_at"), str) or not RFC3339_Z.match(ch["changed_at"]):
            problems.append(f"{name}: changed_at is {ch.get('changed_at')!r}, not an RFC 3339 UTC instant")
    rec.expect("MEM-29", not problems, "; ".join(problems[:4]), "the same summary as memory_list, with changed_at")

    life = {p: (latest.get(p) or {}).get("summary", {}).get("lifecycle") for p in (b, d)}
    rec.expect("MEM-31", life == {b: "stale", d: "archived"},
               f"a stale and an archived page are in the feed with lifecycle {list(life.values())}",
               "stale and archived pages are listed with their lifecycle")

    fresh = _walk(c)
    seen = {x["path"] for x in fresh.pages()}
    missing = [p.rsplit("/", 1)[-1] for p in (a, b, d) if p not in seen]
    rec.expect("MEM-26", fresh.error is None and not missing,
               fresh.why() if fresh.error is not None else f"a sync without a cursor does not list {missing}",
               f"a sync without a cursor listed {len(seen)} pages, the test pages among them")

    # MEM-40: no result holds more than limit, and the calls that has_more asked for brought the rest.
    two = _walk(c, start.cursor, limit=2)
    problems = []
    if two.error is not None:
        problems.append(two.why())
    for walk, limit in ((step, 1), (two, 2)):
        if walk.sizes and max(walk.sizes) > limit:
            problems.append(f"a call with limit {limit} returned {max(walk.sizes)} changes")
    lost = [p.rsplit("/", 1)[-1] for p in (a, b, d) if p not in {x["path"] for x in two.pages()}]
    if two.error is None and lost:
        problems.append(f"following has_more with limit 2 did not bring {lost}")
    rec.expect("MEM-40", not problems, "; ".join(problems),
               f"no result held more than limit (limit 1 over {len(step.sizes)} calls, limit 2 over "
               f"{len(two.sizes)}), and following has_more brought every change")

    # MEM-41: every page summary in the feed has an id.
    shown = start.pages() + step.pages() + again.pages() + fresh.pages()
    bare = sorted({x["path"].rsplit("/", 1)[-1] for x in shown if not isinstance(x.get("id"), str) or not x["id"]})
    if not shown:
        rec.skip("MEM-41", "the feed listed no page")
    else:
        rec.expect("MEM-41", not bare, f"page summaries in the feed without an id: {bare[:4]}",
                   f"{len(shown)} page summaries in the feed, each with an id")

    cursors = start.cursors + step.cursors + again.cursors + fresh.cursors
    needles = [canary, title, a, "pcp-conformance/"]
    found = sorted({n for cur in cursors for text in _decodings(cur) for n in needles if n in text})
    rec.expect("MEM-27", not found, f"a cursor carries {found}",
               f"no path, title or body text in {len(cursors)} cursors, read plain, as base64 and as hex")


@check("MEM-30", "MEM-33", "MEM-34", "MEM-35", "MEM-36", tools=("memory_changes", "memory_write"), writes=True)
def change_feed_removals(t, rec):
    ids = ("MEM-30", "MEM-33", "MEM-34", "MEM-35", "MEM-36")
    if not _uses(t, rec, ids):
        return
    t.need_writes()
    full = t.mcp(_full(t))
    reader = t.mcp(t.token(["memory:read"]))
    canary = t.canary("gone")
    tag = canary[-6:]
    title = f"Gone title {canary}"
    hidden, turned, expiring, deleted = (t.test_path(f"gone-{x}-{tag}") for x in ("hidden", "turned", "expiring", "deleted"))
    pid = {hidden: _put(full, hidden, f"Hidden {canary}hid", title=title, sensitivity="sensitive"),
           turned: _put(full, turned, f"Turned {canary}", title=title),
           expiring: _put(full, expiring, f"Expiring {canary}", title=title)}
    try:
        hook = _hook(t)
        pid[deleted] = _put(full, deleted, f"Deleted {canary}", title=title)
    except Skip:
        hook = None
    pid = {p: _id_of(full, p, i) for p, i in pid.items()}
    crew = _team_setup(t, canary, title)

    tip = _tip(reader, rec, ids)
    if tip is None:
        return
    first = {x["path"] for x in tip.pages()}

    # What takes the pages out of the reader's reach.
    r = full.call("memory_write", {"path": turned, "body": f"Turned {canary}",
                                   "frontmatter": {"title": title, "sensitivity": "sensitive"}})
    turned_ok = r.result is not None and not r.is_tool_error()
    r = full.call("memory_write", {"path": expiring, "body": f"Expiring {canary}", "frontmatter": {"title": title, "expires": PAST}})
    expired_ok = r.result is not None and not r.is_tool_error()
    # The hidden page changes too, and then goes: the reader never could read it, so it hears nothing.
    full.call("memory_write", {"path": hidden, "body": f"Hidden again {canary}hid",
                               "frontmatter": {"title": title, "expires": PAST}})
    if hook:
        hook("delete", path=deleted)
    _team_change(crew)

    nxt = _walk(reader, tip.cursor)
    if nxt.error is not None:
        for rid in ids:
            rec.fail(rid, nxt.why())
        return
    gone = nxt.removals()
    later = {x["path"] for x in nxt.pages()}
    crew_feed = _team_walk(crew)

    # MEM-30: nothing of pages the caller cannot read.
    problems = []
    both = tip.blob() + nxt.blob()
    if canary + "hid" in both or hidden in both:
        problems.append("a sensitive page is in the feed of a token without memory.sensitive:read")
    if turned_ok and turned in later:
        problems.append("a page that became sensitive is still listed as a page")
    if turned not in first:
        problems.append("a page the token can read is missing from a sync without a cursor")
    problems += crew_feed.get("MEM-30", [])
    rec.expect("MEM-30", not problems, "; ".join(problems),
               "pages the token cannot read are not in its feed" + crew_feed.get("note", ""))

    # MEM-34: a page that left the caller's reach is a removal with reason deleted.
    problems, checked = [], []
    if not turned_ok:
        problems.append("the server refused to make a page sensitive")
    else:
        checked.append("made sensitive")
        problems += _removal_problems(gone, pid[turned], "deleted", "the page that became sensitive")
    problems += crew_feed.get("MEM-34", [])
    checked += crew_feed.get("checked", [])
    rec.expect("MEM-34", not problems, "; ".join(problems),
               f"listed as a removal with reason deleted ({', '.join(checked)}; a narrowed grant or access list "
               "needs a person)")

    # MEM-33: deleted, erased and expired pages are removals with that reason.
    problems, checked = [], []
    if expired_ok:
        checked.append("expired")
        problems += _removal_problems(gone, pid[expiring], "expired", "the page past its expires")
    if hook:
        checked.append("deleted")
        problems += _removal_problems(gone, pid[deleted], "deleted", "the deleted page")
    if not checked:
        rec.skip("MEM-33", "the server refused a past expires, and there is no --changes-hook to delete a page")
    else:
        rec.expect("MEM-33", not problems, "; ".join(problems),
                   f"removals with their reason ({', '.join(checked)}; "
                   f"{'erased needs' if hook else 'deleted and erased need'} a hook or a person)")

    # MEM-35: what a removal carries.
    mine = {p: gone[i] for p, i in pid.items() if i in gone}
    problems = []
    for path, rm in mine.items():
        name = path.rsplit("/", 1)[-1].rsplit("-", 1)[0]
        lacks = [k for k in ("id", "partition", "changed_at", "reason") if not isinstance(rm.get(k), str) or not rm[k]]
        if lacks:
            problems.append(f"{name}: no {', '.join(lacks)}")
        elif rm["reason"] not in REASONS:
            problems.append(f"{name}: reason {rm['reason']!r}")
        more = sorted(set(rm["raw"]) - REMOVAL_MEMBERS)
        if more:
            problems.append(f"{name}: the removal has other members: {more}")
        raw = json.dumps(rm["raw"])
        shown = [what for what, needle in (("path", path), ("title", title), ("body", canary)) if needle in raw]
        if shown:
            problems.append(f"{name}: the removal carries the page's {', '.join(shown)}")
    problems += crew_feed.get("MEM-35", [])
    if not mine and not problems:
        rec.skip("MEM-35", "no removal was listed, so there is none to look at")
    else:
        rec.expect("MEM-35", not problems, "; ".join(problems[:4]),
                   f"{len(mine)} removals carry id, partition, changed_at and reason, and nothing else")

    # MEM-36: no removal for a page the caller never could read.
    problems = []
    if pid[hidden] and (pid[hidden] in gone or pid[hidden] in nxt.blob()):
        problems.append("a removal is listed for a sensitive page the token never could read")
    problems += crew_feed.get("MEM-36", [])
    rec.expect("MEM-36", not problems, "; ".join(problems),
               "a page the caller never could read changed and went, and its feed says nothing")


def _removal_problems(gone, pid, reason, what):
    if not pid:
        return [f"{what} has no id the suite can learn, so its removal cannot be told apart"]
    rm = gone.get(pid)
    if rm is None:
        return [f"{what} is not listed as a removal"]
    if rm.get("reason") != reason:
        return [f"{what} is a removal with reason {rm.get('reason')!r}, not {reason}"]
    return []


def _team_setup(t, canary, title):
    """In a team context with a second principal: a page that will move out of that principal's
    reach, and a page it never could read. None when the run has no second principal."""
    if "partitions" not in t.features():
        return None
    try:
        k = further.cast(t)
        b = t.mcp(team._second(t, ["memory:read"]))
        tag = canary[-6:]
        moving, never = t.test_path(f"gone-moving-{tag}"), t.test_path(f"gone-never-{tag}")
        ids = {moving: _put(k.a, moving, f"Moving {canary}", title=title, partition=k.further),
               never: _put(k.a, never, f"Never {canary}nev", title=title, partition=k.private)}
        ids = {p: _id_of(k.a, p, i) for p, i in ids.items()}
        tip = _walk(b)
    except Skip:
        return None
    return {"k": k, "b": b, "moving": moving, "never": never, "ids": ids, "tip": tip, "canary": canary, "title": title}


def _team_change(crew):
    if not crew:
        return
    k, title, canary = crew["k"], crew["title"], crew["canary"]
    r = k.a.call("memory_write", {"path": crew["moving"], "body": f"Moving {canary}",
                                  "frontmatter": {"title": title, "partition": k.private}})
    crew["moved"] = r.result is not None and not r.is_tool_error()
    k.a.call("memory_write", {"path": crew["never"], "body": f"Never again {canary}nev",
                              "frontmatter": {"title": title, "expires": PAST}})


def _team_walk(crew):
    """Problems per requirement id, from the second principal's feed."""
    if not crew:
        return {}
    out = {"MEM-30": [], "MEM-34": [], "MEM-35": [], "MEM-36": [], "checked": [],
           "note": ", nor pages in a partition the second principal cannot read"}
    tip, k = crew["tip"], crew["k"]
    if tip.error is not None or not tip.cursor:
        out["MEM-30"].append("the second principal's memory_changes failed")
        return out
    nxt = _walk(crew["b"], tip.cursor)
    if nxt.error is not None:
        out["MEM-34"].append("the second principal: " + nxt.why())
        return out
    both, gone = tip.blob() + nxt.blob(), nxt.removals()
    if crew["canary"] + "nev" in both or crew["never"] in both:
        out["MEM-30"].append("a page in a partition the second principal cannot read is in its feed")
    mid, nid = crew["ids"][crew["moving"]], crew["ids"][crew["never"]]
    if crew.get("moved"):
        out["checked"].append("moved to a partition the caller cannot read")
        problems = _removal_problems(gone, mid, "deleted", "the page that moved to another partition")
        out["MEM-34"] += problems
        if not problems and gone[mid].get("partition") != k.further:
            out["MEM-35"].append(f"moving: partition is {gone[mid].get('partition')!r}, not the last one the "
                                 f"caller could read it in ({k.further!r})")
        if crew["moving"] in {x["path"] for x in nxt.pages()}:
            out["MEM-30"].append("a page that moved to a partition the second principal cannot read is still listed")
    if nid and (nid in gone or nid in nxt.blob()):
        out["MEM-36"].append("a removal is listed for a page in a partition the second principal never could read")
    return out


@check("MEM-32", tools=("memory_changes", "memory_propose", "review_resolve"), writes=True)
def change_feed_review(t, rec):
    if not _uses(t, rec, ("MEM-32",)):
        return
    if "review" not in t.features():
        rec.na("MEM-32", "the context does not use review")
        return
    t.need_writes()
    a = team._owner(t)
    tip = _tip(a, rec, ("MEM-32",))
    if tip is None:
        return
    canary = t.canary("prop")
    path = t.test_path("feed-proposal-" + canary[-6:])
    p = a.call("memory_propose", {"path": path, "body": f"Proposed {canary}", "frontmatter": {"title": "feed proposal"}})
    if p.result is None or p.is_tool_error():
        raise Skip(f"memory_propose failed: {p.error_code() or p.rpc_error or p.http_status}")
    mid = _walk(a, tip.cursor)
    if mid.error is not None:
        rec.fail("MEM-32", mid.why())
        return
    problems = []
    if path in mid.blob() or canary in mid.blob():
        problems.append("a proposal is listed before it is approved")
    tools = {x["name"] for x in (a.list_tools()[1] or [])}
    note = "a proposal is not listed"
    if "review_resolve" in tools:
        res = a.call("review_resolve", {"path": path, "revision": (p.structured() or {}).get("revision", ""),
                                        "verb": "approve"})
        if res.result is None or res.is_tool_error():
            note += f" (it could not be approved here: {res.error_code() or res.http_status})"
        else:
            after = _walk(a, mid.cursor)
            if path not in {x["path"] for x in after.pages()}:
                problems.append("the page is not listed once its proposal is approved")
            note += ", and the page is listed once it is approved"
    else:
        note += " (reviews are resolved outside PCP here; that the page then appears needs a person)"
    rec.expect("MEM-32", not problems, "; ".join(problems), note)


@check("MEM-37", tools=("memory_changes",))
def change_feed_cursor_expired(t, rec):
    if not _uses(t, rec, ("MEM-37",)):
        return
    c = t.mcp(t.token(["memory:read"]))
    tip = _tip(c, rec, ("MEM-37",))
    if tip is None:
        return

    def got(r):
        return r.error_code() or ("a result" if r.result is not None else r.rpc_error or f"HTTP {r.http_status}")

    # A cursor the server never issued: made up here, so it needs no hook.
    problems, checked = [], ["a cursor the server did not issue"]
    made_up = "pcpconf-" + secrets.token_urlsafe(18)
    r = c.call("memory_changes", {"cursor": made_up})
    if r.error_code() != "cursor_expired":
        problems.append(f"a cursor the server did not issue gave {got(r)!r}, not cursor_expired")
    try:
        hook = _hook(t)
    except Skip:
        hook = None
    if hook:
        checked.append("an expired one")
        hook("expire")
        r = c.call("memory_changes", {"cursor": tip.cursor})
        if r.error_code() != "cursor_expired":
            problems.append(f"an expired cursor gave {got(r)!r}, not cursor_expired")
    fresh = _walk(c)
    if fresh.error is not None:
        problems.append("after cursor_expired, a call without a cursor failed: " + fresh.why())
    rec.expect("MEM-37", not problems, "; ".join(problems),
               f"cursor_expired for {' and '.join(checked)}, and a sync from the start then works" +
               ("" if hook else " (a cursor past the window needs --changes-hook or a person)"))


@check("CONN-33", tools=("memory_changes",), writes=True, needs=("--connection-hook",))
def kept_pages_in_feed(t, rec):
    if not _uses(t, rec, ("CONN-33",)):
        return
    t.need_writes()
    c = t.mcp(t.token(["memory:read"]))
    with conn._test_connection(t, "f", data="kept") as (cid, hook):
        tip = _tip(c, rec, ("CONN-33",))
        if tip is None:
            return
        paths = hook("sync", id=cid).get("pages") or []
        if not paths:
            raise Skip("the hook's sync wrote no pages")
        nxt = _walk(c, tip.cursor)
        listed = {x["path"]: x for x in nxt.pages()}
        problems = [f"{p.rsplit('/', 1)[-1]}: a kept page is not in the feed" for p in paths if p not in listed]
        ids = {p: listed[p]["id"] or _id_of(c, p) for p in paths if p in listed}
        hook("remove", id=cid)                    # deletes the kept pages (SPEC §6.7 item 7)
        after = _walk(c, nxt.cursor)
        gone = after.removals()
        for p, i in ids.items():
            if c.call("memory_read", {"path": p}).error_code() != "not_found":
                continue                          # the server kept the page, so there is no removal to expect
            problems += _removal_problems(gone, i, "deleted", f"{p.rsplit('/', 1)[-1]}, deleted with its connection,")
        rec.expect("CONN-33", not problems, "; ".join(problems[:4]),
                   f"{len(paths)} kept pages were listed, and listed as removals when they were deleted with "
                   "the connection (a page that a sync itself removes needs review)")
