"""CONN checks: connections (SPEC §2.3, §6.3, §6.4, §6.7, §7.1), new in v0.4.

The first checks need no connected service: what discovery reveals, and what a
server does with a scope for a connection that is not there. Checks that need a
connection find it in tools/list (the `pcp.connection` member of a tool's
`_meta`) or take its id from --connection; without one they skip.

Checks that need a connection to come and go (added after consent, removed,
expired, synced) use a test hook given with --connection-hook. They add their
own connections under ids made for the run and remove them when they finish.
The reference server offers the hook in --test-mode (conformance/README.md).
"""
import contextlib
import copy

from ..registry import Skip, check
from .oauth_flow import _authorize_raw, _auto

DATA_VALUES = ("live", "kept")


def _absent_scope(t):
    """A conn.<id> scope for a connection no context has: the id is made for this run."""
    return f"conn.pcpconf{t.run_id}:read"


def _hook(t):
    """The test hook, as a function of (op, **fields). Raises Skip when there is none."""
    url = t.opts.connection_hook
    if not url:
        raise Skip("needs --connection-hook, a test hook that adds and removes connections")

    def call(op, **kw):
        r = t.http.post(url, json_body={"op": op, **kw})
        if r.status != 200 or not r.is_json():
            raise Skip(f"the connection hook refused {op}: HTTP {r.status} {r.text[:160]}")
        return r.json()
    return call


def _cid(t, tag):
    """A connection id made for this run (SPEC §6.1 item 2 grammar)."""
    return f"tc{t.run_id}{tag}"


@contextlib.contextmanager
def _test_connection(t, tag, data="live"):
    hook = _hook(t)
    cid = _cid(t, tag)
    hook("add", id=cid, type="notes", label=f"Test notes {tag}", data=data)
    try:
        yield cid, hook
    finally:
        try:
            hook("remove", id=cid)
        except Skip:
            pass


def _reached(r):
    """True when a tool call ran: neither a protocol error, an HTTP refusal, nor a tool error."""
    return r.result is not None and not r.is_tool_error()


def _conn_token(t, cid, write=False):
    """A fresh token for the default scopes plus conn.<cid>:read, and whether that scope was granted."""
    want = f"conn.{cid}:read"
    tok = t.token(t.default_scopes() + [want] + ([f"conn.{cid}:write"] if write else []), fresh=True)
    granted = set((tok.get("scope") or " ".join(tok.get("_requested", []))).split())
    return tok, want in granted


def _refreshed(t, tok):
    """The token a plain refresh gives, or None."""
    if not tok.get("refresh_token"):
        return None
    r = t.oauth.refresh(tok["refresh_token"])
    return r.json() if r.status == 200 and r.is_json() else None


def _connection_tools(t):
    """{connection id: [tool, ...]} from tools/list with the default token."""
    r, tools = t.mcp(t.any_token()).list_tools()
    if tools is None:
        raise Skip(f"tools/list failed: {r.error or r.rpc_error}")
    found = {}
    for tool in tools:
        meta = (tool.get("_meta") or {}).get("pcp.connection")
        cid = meta.get("id") if isinstance(meta, dict) else None
        if cid is None and t.opts.connection and tool.get("name", "").startswith(t.opts.connection + "_"):
            cid = t.opts.connection
        if cid:
            found.setdefault(cid, []).append(tool)
    return found, tools


@check("CONN-01", "CONN-02")
def discovery_hides_connections(t, rec):
    doc = t.context_doc
    if doc is None:
        raise Skip("no context document")
    shown = [k for k in ("connections", "profile_extensions") if k in doc]
    kind = doc.get("kind")
    if kind == "personal":
        rec.expect("CONN-01", not shown, f"the personal context document carries {', '.join(shown)}",
                   "neither connections nor profile_extensions")
    else:
        rec.na("CONN-01", f"the context is {kind!r}, not personal")
    if kind == "work":
        rec.expect("CONN-02", not shown, f"the work context document carries {', '.join(shown)}",
                   "neither connections nor profile_extensions")
    else:
        rec.na("CONN-02", f"the context is {kind!r}, not work")


@check("CONN-03")
def connection_types_same_everywhere(t, rec):
    docs = {"this context": t.context_doc}
    _, root = t.root_doc
    if root and root.get("multi_context"):
        docs["the root document"] = root
    if t.opts.other_endpoint:
        opts = copy.copy(t.opts)
        opts.endpoint, opts.discovery = t.opts.other_endpoint, None
        other = type(t)(opts, out=t.out)
        if other.context_doc is not None:
            docs["the other context"] = other.context_doc
    docs = {k: v for k, v in docs.items() if v is not None}
    lists = {k: v.get("connection_types") for k, v in docs.items()}
    if all(v is None for v in lists.values()):
        rec.na("CONN-03", "no document carries connection_types")
        return
    if len(docs) < 2:
        raise Skip("one document only; give --other-endpoint, or run against a multi-context host")
    values = {k: sorted(v) if isinstance(v, list) else v for k, v in lists.items()}
    first = next(iter(values.values()))
    differ = [f"{k}: {v}" for k, v in values.items() if v != first]
    rec.expect("CONN-03", not differ, "connection_types differ: " + "; ".join(f"{k}: {v}" for k, v in values.items()),
               f"the same in {', '.join(docs)} (that it does not change when a connection is added "
               "or removed needs a person to check)")


@check("CONN-05", "CONN-06")
def absent_connection_scopes(t, rec):
    try:
        _auto(t)
    except Skip as e:
        for rid in ("CONN-05", "CONN-06"):
            rec.skip(rid, str(e))
        return
    absent = _absent_scope(t)
    base = t.default_scopes()
    # A request that also names a connection the context does not have.
    tok = t.token(base + [absent], fresh=True)
    stated = tok.get("scope")
    granted = set((stated or " ".join(base + [absent])).split())
    rec.expect("CONN-05", absent not in granted,
               f"{absent} was granted" + ("" if stated else " (the token response has no scope, which says "
                                                             "every requested scope was granted)"),
               f"{absent} was not granted")
    problems = []
    if stated is None:
        problems.append("the token response has no scope member, so it does not say the scope was dropped")
    if not set(base) <= granted:
        problems.append(f"the rest of the request was not granted: missing {sorted(set(base) - granted)}")
    # A request that names nothing grantable is answered with invalid_scope.
    _, params, _ = _authorize_raw(t, [absent])
    if params is None:
        problems.append("a request for only an absent connection's scope did not redirect back")
    elif params.get("error") != "invalid_scope":
        got = "a code" if "code" in params else f"error {params.get('error')!r}"
        problems.append(f"a request for only an absent connection's scope gave {got}, not invalid_scope")
    elif absent.split(":")[0].removeprefix("conn.") in (params.get("error_description") or ""):
        problems.append("the invalid_scope description names the connection, which can reveal why it was dropped")
    rec.expect("CONN-06", not problems, "; ".join(problems),
               "dropped from a wider request, invalid_scope when it is all that was asked")


@check("CONN-07", "CONN-08", "CONN-09", needs=("--connection-hook",))
def connection_lifecycle(t, rec):
    hook = _hook(t)
    _auto(t)
    cid = _cid(t, "a")
    search = f"{cid}_search"
    # CONN-07: a grant made before the connection existed never reaches it, not even after a refresh.
    before, _ = _conn_token(t, cid)
    hook("add", id=cid, type="notes", label="Test notes a", data="live")
    try:
        problems = []
        if _reached(t.mcp(before).call(search, {"query": "lisbon"})):
            problems.append("a token granted before the connection was added can call its tool")
        after = _refreshed(t, before)
        if after and f"conn.{cid}:read" in (after.get("scope") or ""):
            problems.append("a refresh widened the grant to the new connection's scope")
        if after and _reached(t.mcp(after).call(search, {"query": "lisbon"})):
            problems.append("a refreshed token can call the new connection's tool")
        rec.expect("CONN-07", not problems, "; ".join(problems),
                   "not reachable under the earlier grant" + (", nor after a refresh" if after else
                                                              " (no refresh token to try)"))

        # CONN-09: a new label, an expired sign-in and its repair leave the id alone.
        hook("relabel", id=cid, label="Renamed test notes")
        hook("expire", id=cid)
        hook("restore", id=cid)
        found, _ = _connection_tools(t)
        tools = found.get(cid) or []
        metas = [(x.get("_meta") or {}).get("pcp.connection") or {} for x in tools]
        rec.expect("CONN-09", bool(tools) and all(m.get("id", cid) == cid for m in metas),
                   f"after a new label and a new sign-in the tools of {cid} are "
                   f"{[x.get('name') for x in tools] or 'gone'}",
                   "the id survives a new label and a new sign-in (a restore is checked with the archive)")

        # CONN-08: removing the connection takes its scopes out of every grant, so a new connection
        # given the same id is not reachable under the old grant.
        tok, granted = _conn_token(t, cid)
        if not granted:
            rec.skip("CONN-08", f"the server did not grant conn.{cid}:read for a present connection")
            return
        if not _reached(t.mcp(tok).call(search, {"query": "lisbon"})):
            rec.skip("CONN-08", f"a token with conn.{cid}:read cannot call {search}, so removal cannot be told apart")
            return
        hook("remove", id=cid)
        problems = []
        after = _refreshed(t, tok)
        if after and f"conn.{cid}:read" in (after.get("scope") or "").split():
            problems.append("after the connection was removed, a refresh of the grant still carries its scope")
        try:
            hook("add", id=cid, type="notes", label="Test notes a, again", data="live")
            readded = True
        except Skip:
            readded = False          # a server may refuse to reuse the id; the refresh above still tells
        if readded:
            if _reached(t.mcp(tok).call(search, {"query": "lisbon"})):
                problems.append("the old token reaches a new connection with the removed one's id")
            if after and _reached(t.mcp(after).call(search, {"query": "lisbon"})):
                problems.append("a refresh of the old grant reaches the new connection")
        if not after and not readded:
            rec.skip("CONN-08", "no refresh token, and the hook would not add a connection under the removed id")
            return
        rec.expect("CONN-08", not problems, "; ".join(problems),
                   "the removed connection's scope left the grant" +
                   ("; its id reused is not reachable" if readded else ""))
    finally:
        try:
            hook("remove", id=cid)
        except Skip:
            pass


@check("CONN-04", "CONN-11", "CONN-26")
def connection_tools(t, rec):
    found, _ = _connection_tools(t)
    if not found and not t.opts.connection and t.opts.connection_hook:
        with _test_connection(t, "t"):
            return _connection_tools_check(t, rec)
    return _connection_tools_check(t, rec)


def _connection_tools_check(t, rec):
    doc = t.context_doc or {}
    found, _ = _connection_tools(t)
    data = doc.get("connection_data")
    if data is not None and data not in DATA_VALUES:
        rec.fail("CONN-26", f"connection_data is {data!r}, not live or kept")
    if t.opts.connection:
        rec.expect("CONN-04", t.opts.connection in found,
                   f"tools/list shows no tool of connection {t.opts.connection!r} to the default token",
                   f"tools of {t.opts.connection!r} are listed")
    elif found:
        rec.ok("CONN-04", f"connection tools listed: {', '.join(sorted(found))}")
    else:
        rec.skip("CONN-04", "no connection found in tools/list; give --connection <id>")
    if not found:
        rec.na("CONN-11", "no connection tools")
        if data is None or data in DATA_VALUES:
            rec.na("CONN-26", "no connection tools to compare with connection_data")
        return
    title_problems, data_problems, kinds = [], [], set()
    for cid, tools in found.items():
        for tool in tools:
            meta = (tool.get("_meta") or {}).get("pcp.connection") or {}
            label = meta.get("label")
            title = tool.get("title") or (tool.get("annotations") or {}).get("title") or ""
            if label and label not in title:
                title_problems.append(f"{tool.get('name')}: title {title!r} does not name {label!r}")
            elif not label and not title:
                title_problems.append(f"{tool.get('name')}: no title")
            if meta:
                if meta.get("id") != cid or not meta.get("type"):
                    data_problems.append(f"{tool.get('name')}: pcp.connection is {meta}")
                d = meta.get("data")
                if d is not None and d not in DATA_VALUES:
                    data_problems.append(f"{tool.get('name')}: data is {d!r}")
                kinds.add(d)
    rec.expect("CONN-11", not title_problems, "; ".join(title_problems[:5]),
               "connection tool titles name their connection (the consent screen needs a person to check)")
    if data == "live" and "kept" in kinds:
        data_problems.append("connection_data says live, but a connection declares kept")
    if not (data is not None and data not in DATA_VALUES):
        rec.expect("CONN-26", not data_problems, "; ".join(data_problems[:5]))


@check("CONN-13", "CONN-17", needs=("--connection-hook",))
def connection_calls(t, rec):
    _auto(t)
    with _test_connection(t, "c") as (cid, hook):
        search = f"{cid}_search"
        tok, granted = _conn_token(t, cid)
        if not granted:
            for rid in ("CONN-13", "CONN-17"):
                rec.skip(rid, f"the server did not grant conn.{cid}:read for a present connection")
            return
        c = t.mcp(tok)
        _, tools = c.list_tools()
        tool = next((x for x in tools or [] if x.get("name") == search), None)
        r = c.call(search, {"query": "lisbon"})
        problems = []
        if tool is None:
            problems.append(f"{search} is not listed")
        elif (tool.get("annotations") or {}).get("openWorldHint") is not True:
            problems.append(f"{search} does not set openWorldHint: true")
        if not _reached(r):
            problems.append(f"{search} failed: {r.error_code() or r.rpc_error or r.http_status}")
        else:
            text = r.tool_text()
            if "<memory_data" not in text or 'kind="connection"' not in text:
                problems.append('the result text is not framed in <memory_data kind="connection"> elements')
        rec.expect("CONN-17", not problems, "; ".join(problems),
                   'results framed with kind="connection" (that annotations are the host\'s own needs review)')

        hook("expire", id=cid)
        r = c.call(search, {"query": "lisbon"})
        err = ((r.structured() or {}).get("error") or {}) if isinstance(r.structured(), dict) else {}
        problems = []
        if r.error_code() != "action_required":
            problems.append(f"a connection whose sign-in expired gave {r.error_code() or r.rpc_error or r.http_status}, "
                            "not action_required")
        elif err.get("connection") != cid:
            problems.append(f"structuredContent.error.connection is {err.get('connection')!r}, not {cid!r}")
        raw = r.response.text if r.response is not None else ""
        if "pcpsourceleak" in raw:
            problems.append("the error carries what the source returned (CONN-14)")
        rec.expect("CONN-13", not problems, "; ".join(problems), "action_required, naming the connection")


@check("CONN-28", writes=True, needs=("--connection-hook",))
def kept_pages(t, rec):
    _auto(t)
    t.need_writes()
    with _test_connection(t, "k", data="kept") as (cid, hook):
        out = hook("sync", id=cid)
        paths = out.get("pages") or []
        if not paths:
            raise Skip("the hook's first sync wrote no pages")
        # The default grant of a team context can only propose, and a proposal changes nothing yet.
        tok = t.token(sorted(set(t.default_scopes()) | {"memory:write"}), fresh=True)
        c = t.mcp(tok)
        problems, pages = [], {}
        for path in paths:
            r = c.call("memory_read", {"path": path})
            sc = r.structured() or {}
            fm = sc.get("frontmatter") or {}
            if not _reached(r):
                problems.append(f"{path}: memory_read failed ({r.error_code()})")
                continue
            pages[path] = sc
            state = (fm.get("review") or {}).get("state", "approved")
            if state != "approved":
                problems.append(f"{path}: review state {state}, not approved")
            if fm.get("lifecycle") != "stale":
                problems.append(f"{path}: lifecycle {fm.get('lifecycle')!r}, not stale")
            if (fm.get("source") or {}).get("connection") != cid:
                problems.append(f"{path}: source.connection is not {cid}")
        if pages:
            # A principal changes one kept page; the next sync leaves it alone and updates the others.
            mine, rest = paths[0], paths[1:]
            body = f"Changed by a person ({t.run_id})."
            w = c.call("memory_write", {"path": mine, "body": body,
                                        "frontmatter": {"title": (pages[mine].get("frontmatter") or {}).get("title", "x")},
                                        "expected_updated": (pages[mine].get("frontmatter") or {}).get("updated")})
            if not _reached(w):
                problems.append(f"{mine}: a principal could not change a kept page ({w.error_code()})")
            elif (w.structured() or {}).get("applied") is False:
                raise Skip("the write became a proposal: needs a principal who can write the kept pages")
            else:
                hook("sync", id=cid)
                r = c.call("memory_read", {"path": mine})
                if (r.structured() or {}).get("body") != body:
                    problems.append(f"{mine}: a sync overwrote a page a principal changed")
                for path in rest[:1]:
                    r = c.call("memory_read", {"path": path})
                    if (r.structured() or {}).get("body") == pages[path].get("body"):
                        problems.append(f"{path}: a second sync did not update its own page")
        rec.expect("CONN-28", not problems, "; ".join(problems[:5]),
                   "kept pages are approved and stale; a sync changes only its own pages")
