"""Further partitions of a page, `also_in` (SPEC §5.3, §5.5, §7.3), and a partition's own
`encryption` (SPEC §2.4, §9.1.9). New in v0.4.

The also_in checks need what the partition checks need: a second principal
(--second-token or --second-login) and a partition the first principal can
write and the second cannot read (--private-partition). The other partitions
they use are found in the two principals' partition_list answers:

  further   the first principal writes it, the second reads it (best: also writes it)
  hidden    the first writes it, the second cannot read it, and it is not the private one
  read-only the second reads it and cannot write it

Parts that need a partition the context does not have are skipped, and say so.
"""
import datetime
import json

from ..registry import Skip, check
from . import team

RANK = {"device": 0, "user": 1, "host": 2}


def _blob(r):
    return json.dumps(r.message) if r.message else ""


def _rights(c):
    """{partition: rights} from partition_list."""
    r = c.call("partition_list", {})
    sc = r.structured() or {}
    if r.result is None or r.is_tool_error():
        raise Skip(f"partition_list failed: {r.error_code() or r.rpc_error or r.http_status}")
    return {p.get("name"): set(p.get("access") or p.get("rights") or []) for p in sc.get("partitions") or []}


class Cast:
    """Two principals and the partitions the checks use."""


def cast(t):
    if "further_cast" in t._cache:
        return t._cache["further_cast"]
    private = t.opts.private_partition
    if not private:
        raise Skip("pass --private-partition: one the first principal can write and the second cannot read")
    t.need_writes()
    k = Cast()
    k.a = team._owner(t)
    k.b = t.mcp(team._second(t, ["memory:read", "memory:write", "memory:propose"]))
    k.pa, k.pb = _rights(k.a), _rights(k.b)
    if "write" not in k.pa.get(private, ()):
        raise Skip(f"the first principal cannot write to {private}")
    if "read" in k.pb.get(private, ()):
        raise Skip(f"the second principal can read {private}")
    both = [n for n in k.pa if n != private and "write" in k.pa[n] and "read" in k.pb.get(n, ())]
    if not both:
        raise Skip("needs a partition the first principal can write and the second can read")
    both.sort(key=lambda n: ("write" not in k.pb[n], n == "default", n))
    k.private, k.further = private, both[0]
    hidden = sorted(n for n in k.pa if n != private and "write" in k.pa[n] and "read" not in k.pb.get(n, ()))
    k.hidden = hidden[0] if hidden else None
    k.b_write = k.further if "write" in k.pb[k.further] else next((n for n in sorted(k.pb) if "write" in k.pb[n]), None)
    ro = sorted(n for n in k.pb if "read" in k.pb[n] and "write" not in k.pb[n] and n != k.b_write)
    k.b_read_only = next((n for n in ro if "write" in k.pa.get(n, ())), None)
    k.b_other = next((n for n in sorted(k.pb) if "read" in k.pb[n] and n != k.further), None)
    k.spare = k.hidden or next((n for n in sorted(k.pa) if "write" in k.pa[n] and n not in (private, k.further)), None)
    t._cache["further_cast"] = k
    return k


def _write(c, path, body, **fm):
    fm.setdefault("title", path.rsplit("/", 1)[-1])
    return c.call("memory_write", {"path": path, "body": body, "frontmatter": fm})


def _ok(r):
    return r.result is not None and not r.is_tool_error() and (r.structured() or {}).get("applied") is not False


def _code(r):
    return r.error_code() or r.rpc_error or (f"HTTP {r.http_status}" if r.http_status != 200 else "success")


def _fm(c, path):
    return (c.call("memory_read", {"path": path}).structured() or {}).get("frontmatter") or {}


def _na(t, rec, ids):
    if "partitions" in t.features():
        return False
    for rid in ids:
        rec.na(rid, "the context does not use partitions")
    return True


@check("SCOPE-08", "SCOPE-10", "SCOPE-16", "SCOPE-17", "MEM-24",
       tools=("memory_write", "memory_read", "memory_search", "memory_list", "partition_list"), writes=True)
def further_partition_readers(t, rec):
    ids = ("SCOPE-08", "SCOPE-10", "SCOPE-16", "SCOPE-17", "MEM-24")
    if _na(t, rec, ids):
        return
    k = cast(t)
    a, b = k.a, k.b
    canary = t.canary("also")
    tag = canary[-6:]
    prefix = t.test_path(f"further-{tag}-")
    page = prefix + "shared"
    also = [k.further] + ([k.hidden] if k.hidden else [])
    w = _write(a, page, f"Further {canary}", partition=k.private, also_in=also)
    if not _ok(w):
        rec.fail("SCOPE-08", f"a page in {k.private} with also_in {also} was refused: {_code(w)} {w.tool_text()[:80]}")
        for rid in ids[1:]:
            rec.skip(rid, "the server refused a page with also_in")
        return
    rd = b.call("memory_read", {"path": page})
    se = b.call("memory_search", {"query": canary})
    ls = b.call("memory_list", {"prefix": prefix})
    hits = [x for x in (se.structured() or {}).get("results") or [] if x.get("path") == page]
    lhits = [x for x in (ls.structured() or {}).get("pages") or [] if x.get("path") == page]
    missing = []
    if canary not in _blob(rd):
        missing.append(f"memory_read ({_code(rd)})")
    if not hits:
        missing.append("memory_search")
    if not lhits:
        missing.append("memory_list")
    rec.expect("SCOPE-08", not missing,
               f"a principal with read on {k.further}, which the page lists in also_in, cannot reach it through "
               f"{', '.join(missing)}", f"read, found and listed through {k.further}")
    if not hits and not lhits:
        rec.skip("MEM-24", "the page was not found through its further partition at all")
    else:
        rec.expect("MEM-24", len(hits) <= 1 and len(lhits) <= 1,
                   f"the page came back {len(hits)} times from memory_search and {len(lhits)} times from memory_list",
                   "one result in search and in the list")

    # SCOPE-16: the owner partition's name, and only the further partitions the reader can read.
    fm = (rd.structured() or {}).get("frontmatter") or {}
    if canary not in _blob(rd):
        rec.skip("SCOPE-16", "the reader could not read the page")
    else:
        problems = []
        if fm.get("partition") != k.private:
            problems.append(f"partition is {fm.get('partition')!r}, not the owner partition")
        if fm.get("also_in") != [k.further]:
            problems.append(f"also_in is {fm.get('also_in')!r}; the reader can read only {k.further!r}")
        if k.hidden and any(f'"{k.hidden}"' in _blob(r) for r in (rd, se, ls)):
            problems.append("a further partition the reader cannot read is named")
        rec.expect("SCOPE-16", not problems, "; ".join(problems),
                   "the owner partition and the readable further partition, nothing else" +
                   ("" if k.hidden else " (no partition here that the second principal cannot read, besides the owner)"))

    # SCOPE-17: partition filters.
    problems = []
    lf = b.call("memory_list", {"prefix": prefix, "partition": k.further})
    sf = b.call("memory_search", {"query": canary, "partitions": [k.further]})
    la = a.call("memory_list", {"prefix": prefix, "partition": k.private})
    if page not in _blob(lf):
        problems.append(f"memory_list with partition {k.further} leaves the page out ({_code(lf)})")
    if page not in _blob(sf):
        problems.append(f"memory_search with partitions [{k.further}] leaves the page out ({_code(sf)})")
    if page not in _blob(la):
        problems.append(f"memory_list with the owner partition leaves the page out ({_code(la)})")
    if k.b_other:
        lo = b.call("memory_list", {"prefix": prefix, "partition": k.b_other})
        if page in _blob(lo):
            problems.append(f"memory_list with partition {k.b_other}, which the page is not in, returns it")
    # The reader cannot read the owner partition, so a filter on the owner never matches the page for it.
    for name, args in (("memory_list", {"prefix": prefix, "partition": k.private}),
                       ("memory_search", {"query": canary, "partitions": [k.private]})):
        if page in _blob(b.call(name, args)):
            problems.append(f"{name} filtered on the owner partition returns the page to a caller who cannot "
                            "read that partition")
    rec.expect("SCOPE-17", not problems, "; ".join(problems),
               "matched by its owner partition for its reader and by the further partition the caller reads, "
               "and not by the owner partition for a caller who cannot read it")

    # SCOPE-10: also_in opens the page to nobody else.
    if not k.hidden:
        rec.skip("SCOPE-10", "needs a second partition that the first principal can write and the second cannot read")
        return
    c2 = t.canary("closed")
    closed = prefix + "closed"
    w = _write(a, closed, f"Closed {c2}", partition=k.private, also_in=[k.hidden])
    if not _ok(w):
        rec.skip("SCOPE-10", f"the page could not be written: {_code(w)}")
        return
    seen = []
    r = b.call("memory_read", {"path": closed})
    if r.error_code() != "not_found":
        seen.append(f"memory_read gave {_code(r)!r}")
    for name, args in (("memory_search", {"query": c2}), ("memory_list", {"prefix": prefix}), ("context_brief", {})):
        r = b.call(name, args)
        if c2 in _blob(r) or closed in _blob(r):
            seen.append(name)
    rec.expect("SCOPE-10", not seen,
               f"a page in {k.private}, also in {k.hidden}, reached a principal who can read neither: {seen}",
               "a principal who reads neither the owner nor a listed partition cannot reach the page")


@check("SCOPE-09", "SCOPE-11", "SCOPE-12", "SCOPE-14", "SCOPE-15", "MEM-23", "AUD-07",
       tools=("memory_write", "memory_read", "memory_propose", "audit_list"), writes=True)
def further_partition_writes(t, rec):
    ids = ("SCOPE-09", "SCOPE-11", "SCOPE-12", "SCOPE-14", "SCOPE-15", "MEM-23", "AUD-07")
    if _na(t, rec, ids):
        return
    k = cast(t)
    a, b = k.a, k.b
    canary = t.canary("alsow")
    tag = canary[-6:]
    prefix = t.test_path(f"further-{tag}-")
    page = prefix + "owned"
    also = [k.further] + ([k.hidden] if k.hidden else [])
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    w = _write(a, page, f"Owned {canary}", partition=k.private, also_in=also)
    if not _ok(w):
        for rid in ids:
            rec.skip(rid, f"the server refused a page with also_in: {_code(w)}")
        return

    # AUD-07: the write that set also_in is a memory and a partition entry.
    entries = None
    for start in (since, t.started):
        log = a.call("audit_list", {"since": start, "limit": 100})
        if log.result is None or log.is_tool_error():
            break
        entries = (log.structured() or {}).get("entries") or []
        if any({"memory", "partition"} <= set(e.get("categories") or []) for e in entries):
            break
    if entries is None:
        rec.skip("AUD-07", "the first principal cannot call audit_list")
    else:
        rec.expect("AUD-07", any({"memory", "partition"} <= set(e.get("categories") or []) for e in entries),
                   "no audit entry with the categories memory and partition after a write that set also_in",
                   "the write that set also_in is audited as memory and partition")

    # SCOPE-09: the reader's rights on the further partition give it no way to change the page.
    strong = "write" in k.pb[k.further]
    problems = []
    bw = _write(b, page, f"Changed by a reader {canary}", title="owned")
    if bw.result is not None and not bw.is_tool_error():
        problems.append("memory_write by a reader through a further partition was accepted"
                        + (" as a proposal" if (bw.structured() or {}).get("applied") is False else ""))
    tools = {x["name"] for x in (b.list_tools()[1] or [])}
    if "memory_propose" in tools:
        bp = b.call("memory_propose", {"path": page, "body": f"Proposed by a reader {canary}", "frontmatter": {"title": "owned"}})
        if bp.result is not None and not bp.is_tool_error():
            problems.append("memory_propose by a reader through a further partition was accepted")
    body = (a.call("memory_read", {"path": page}).structured() or {}).get("body", "")
    if "by a reader" in body:
        problems.append("the page changed")
    rec.expect("SCOPE-09", not problems, "; ".join(problems),
               f"refused with {_code(bw)}" + (f"; the second principal holds write on {k.further}" if strong else
                                              f"; the second principal has no write on {k.further}, the weaker case"))

    # SCOPE-11: who may add and remove a name.
    problems, parts = [], []
    if k.b_write and k.b_read_only:
        mine = prefix + "added"
        r = _write(b, mine, "listing a partition is a write to it", partition=k.b_write, also_in=[k.b_read_only])
        if r.error_code() != "forbidden":
            problems.append(f"adding {k.b_read_only}, on which the writer has no write, gave {_code(r)!r}, not forbidden")
        parts.append("adding without write on the partition added")
    r = _write(b, page, f"Owned {canary}", title="owned", also_in=[])
    if r.error_code() != "forbidden" or k.further not in (_fm(a, page).get("also_in") or []):
        problems.append(f"removing a name without write on the owner partition gave {_code(r)!r}, not forbidden")
    parts.append("removing without write on the owner partition")
    rec.expect("SCOPE-11", not problems, "; ".join(problems), "forbidden: " + ", ".join(parts))

    # SCOPE-12: values that are never valid.
    nowhere = f"pcpconf-{t.run_id}"
    cases = [(a, "the owner partition", k.private, [k.private]),
             (a, "a repeated name", k.private, [k.further, k.further]),
             (a, "a partition that does not exist", k.private, [nowhere])]
    if k.b_write:
        cases += [(b, "a partition the caller cannot read", k.b_write, [k.private]),
                  (b, "a partition that does not exist (second principal)", k.b_write, [nowhere])]
    problems, texts = [], {}
    for i, (c, what, owner, value) in enumerate(cases):
        path = f"{prefix}invalid-{i}"
        r = _write(c, path, "invalid also_in", partition=owner, also_in=value)
        if r.error_code() != "invalid_input":
            kept = _fm(a, path).get("also_in") if _ok(r) else None
            problems.append(f"{what} gave {_code(r)!r}" + (", and the key was dropped" if _ok(r) and not kept else ""))
        texts[what] = r.tool_text()
    if k.b_write and len({texts[x] for x in list(texts)[3:]}) > 1:
        problems.append("a partition the caller cannot read and one that does not exist get different messages")
    rec.expect("SCOPE-12", not problems, "; ".join(problems[:4]),
               f"invalid_input for {len(cases)} invalid lists" + (", with one message" if k.b_write else ""))

    # SCOPE-14: an update without the key keeps the list; an empty array clears it.
    problems = []
    _write(a, page, f"Owned, second version {canary}", title="owned")
    kept = _fm(a, page)
    if sorted(kept.get("also_in") or []) != sorted(also) or kept.get("partition") != k.private:
        problems.append(f"after an update without also_in the page has partition {kept.get('partition')!r} and "
                        f"also_in {kept.get('also_in')!r}")
    r = _write(a, page, f"Owned, third version {canary}", title="owned", also_in=[])
    cleared = _fm(a, page)
    if not _ok(r) or cleared.get("also_in"):
        problems.append(f"an empty array gave {_code(r)!r} and left also_in {cleared.get('also_in')!r}")
    elif b.call("memory_read", {"path": page}).error_code() != "not_found":
        problems.append("after the list was cleared, the reader of the further partition still reads the page")
    rec.expect("SCOPE-14", not problems, "; ".join(problems), "kept without the key, cleared by an empty array")

    # SCOPE-15: an update changes only the names the caller can read.
    if not (k.hidden and k.b_write and k.b_read_only):
        rec.skip("SCOPE-15", "needs a partition the second principal can write, one it can only read, and one it "
                             "cannot read, all writable by the first")
    else:
        mixed = prefix + "mixed"
        w = _write(a, mixed, f"Mixed {canary}", partition=k.b_write, also_in=[k.b_read_only, k.hidden])
        r = _write(b, mixed, f"Mixed, by the second principal {canary}", title="mixed", also_in=[])
        left = _fm(a, mixed).get("also_in") or []
        if not _ok(w) or not _ok(r):
            rec.skip("SCOPE-15", f"the writes did not apply: {_code(w)}, {_code(r)}")
        else:
            rec.expect("SCOPE-15", left == [k.hidden],
                       f"the second principal cleared the names it can read, and the page is left with {left!r}; "
                       f"the name it cannot read ({k.hidden!r}) is kept and the other removed",
                       "the name the caller cannot read was kept, the one it can read removed")

    # MEM-23: a further partition that becomes the owner leaves the list.
    moved = prefix + "moved"
    names = [k.further] + ([k.spare] if k.spare else [])
    w = _write(a, moved, f"Moved {canary}", partition=k.private, also_in=names)
    r = _write(a, moved, f"Moved {canary}", title="moved", partition=k.further)
    fm = _fm(a, moved)
    if not _ok(w) or not _ok(r):
        rec.skip("MEM-23", f"the page could not be written or moved: {_code(w)}, {_code(r)}")
    else:
        rec.expect("MEM-23", fm.get("partition") == k.further and (fm.get("also_in") or []) == names[1:],
                   f"after the move to {k.further} the page has partition {fm.get('partition')!r} and also_in "
                   f"{fm.get('also_in')!r}, expected {names[1:]}",
                   "the new owner left also_in" + (", the other name stayed" if k.spare else ""))


@check("SCOPE-13", tools=("memory_write",), writes=True)
def also_in_without_partitions(t, rec):
    if "partitions" in t.features():
        rec.na("SCOPE-13", "the context uses partitions")
        return
    t.need_writes()
    c = t.mcp(t.token(["memory:read", "memory:write"]))
    path = t.test_path("also-in-no-partitions")
    problems = []
    r = _write(c, path, "also_in without partitions", also_in=[f"pcpconf-{t.run_id}"])
    if r.error_code() != "invalid_input":
        kept = _fm(c, path).get("also_in") if _ok(r) else None
        problems.append(f"a write with a non-empty also_in gave {_code(r)!r}" +
                        (", and the key was dropped silently" if _ok(r) and not kept else ""))
    # An empty array names no partition: it is accepted and has no effect.
    empty = t.test_path("also-in-empty-no-partitions")
    r = _write(c, empty, "an empty also_in without partitions", also_in=[])
    fm = _fm(c, empty)
    if not _ok(r):
        problems.append(f"a write with an empty also_in gave {_code(r)!r}; it is accepted and has no effect")
    elif fm.get("also_in") or fm.get("partition", "default") != "default":
        problems.append(f"after a write with an empty also_in the page has also_in {fm.get('also_in')!r} and "
                        f"partition {fm.get('partition')!r}")
    rec.expect("SCOPE-13", not problems, "; ".join(problems),
               "invalid_input for a non-empty also_in; an empty array is accepted and has no effect")


@check("SCOPE-18", tools=("memory_write", "memory_propose", "memory_read", "review_resolve"), writes=True)
def also_in_and_review(t, rec):
    if _na(t, rec, ("SCOPE-18",)):
        return
    if "review" not in t.features():
        rec.na("SCOPE-18", "the context does not use review")
        return
    k = cast(t)
    a, b = k.a, k.b
    canary = t.canary("alsor")
    prefix = t.test_path(f"further-{canary[-6:]}-")
    problems, parts = [], []

    # A principal with propose and no write on the owner partition cannot change also_in.
    owner = next((n for n in sorted(k.pb) if "propose" in k.pb[n] and "write" not in k.pb[n]
                  and "write" in k.pa.get(n, ())), None)
    target = next((n for n in sorted(k.pb) if "write" in k.pb[n] and n != owner and "write" in k.pa.get(n, ())), None)
    if owner and target:
        page = prefix + "proposed"
        w = _write(a, page, f"Proposed {canary}", partition=owner)
        plain = b.call("memory_propose", {"path": page, "body": f"Proposed, a plain change {canary}",
                                          "frontmatter": {"title": "proposed"}})
        if _ok(w) and plain.result is not None and not plain.is_tool_error():
            for name in ("memory_propose", "memory_write"):
                r = b.call(name, {"path": page, "body": f"Proposed, with also_in {canary}",
                                  "frontmatter": {"title": "proposed", "also_in": [target]}})
                if r.error_code() != "forbidden":
                    problems.append(f"{name} by a principal with only propose on {owner}, carrying a different "
                                    f"also_in, gave {_code(r)!r}, not forbidden")
            if _fm(a, page).get("also_in"):
                problems.append("the page's also_in changed")
            parts.append(f"a proposal that carries a different also_in is forbidden to a principal with only "
                         f"propose on {owner}")

    # A change that goes through review takes effect when it is approved, not before.
    held = prefix + "held"
    w = _write(a, held, f"Held {canary}", partition=k.private)
    p = a.call("memory_propose", {"path": held, "body": f"Held {canary}",
                                  "frontmatter": {"title": "held", "also_in": [k.further]}})
    if _ok(w) and p.result is not None and not p.is_tool_error():
        if b.call("memory_read", {"path": held}).error_code() != "not_found":
            problems.append("a proposed also_in opened the page before it was approved")
        parts.append("a proposed also_in opens nothing before approval")
        if "review_resolve" in {x["name"] for x in (a.list_tools()[1] or [])}:
            res = a.call("review_resolve", {"path": held, "revision": (p.structured() or {}).get("revision", ""),
                                            "verb": "approve"})
            if res.result is not None and not res.is_tool_error():
                if canary not in _blob(b.call("memory_read", {"path": held})):
                    problems.append("after the proposal was approved, the reader of the further partition "
                                    "cannot read the page")
                parts.append("it takes effect when approved")
    if not parts:
        rec.skip("SCOPE-18", "needs a partition the second principal can propose on and not write, or a proposal "
                             "by the first principal; neither worked here")
    else:
        rec.expect("SCOPE-18", not problems, "; ".join(problems), "; ".join(parts))


@check("KEY-23", "KEY-24", tools=("partition_list",))
def partition_encryption(t, rec):
    if _na(t, rec, ("KEY-23", "KEY-24")):
        return
    tok = t.any_token()
    if "memory:read" not in t.granted(tok) and t.granted(tok):
        raise Skip("the token lacks memory:read")
    r = t.mcp(tok).call("partition_list", {})
    if r.result is None or r.is_tool_error():
        raise Skip(f"partition_list failed: {r.error_code() or r.rpc_error or r.http_status}")
    own = {p.get("name"): p["encryption"] for p in (r.structured() or {}).get("partitions") or [] if "encryption" in p}
    if not own:
        for rid in ("KEY-23", "KEY-24"):
            rec.na(rid, "no partition the token can see declares its own encryption")
        return
    ctx = (t.context_doc or {}).get("encryption") or {}
    shape, widest = [], []
    for name, enc in own.items():
        errs = t.schema_errors("discovery.schema.json", enc, "/$defs/encryption")
        if not errs and enc.get("e2e") is True and enc.get("key_custody") != "device":
            errs = ["e2e is true without device custody"]
        if errs:
            shape.append(f"{name}: {errs[0]}")
            continue
        if RANK[enc["key_custody"]] > RANK.get(ctx.get("key_custody"), 2):
            widest.append(f"{name} declares {enc['key_custody']} custody, wider than the context's {ctx.get('key_custody')}")
        extra = sorted(set(enc["readable_by"]) - set(ctx.get("readable_by") or []))
        if extra:
            widest.append(f"{name} lists {extra} in readable_by, and the context does not")
        if ctx.get("e2e") is True and enc.get("e2e") is not True:
            widest.append(f"the context declares e2e, and {name} does not")
    rec.expect("KEY-23", not shape, "; ".join(shape[:3]),
               f"{len(own)} partition declaration{'s' if len(own) != 1 else ''} follow{'' if len(own) != 1 else 's'} the rules of §2.4")
    if len(shape) == len(own):
        rec.skip("KEY-24", "no valid partition declaration to compare with the context's")
    else:
        rec.expect("KEY-24", not widest, "; ".join(widest[:3]),
                   "the context's encryption is no narrower than any partition the token can see")
