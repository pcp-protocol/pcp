"""CONN checks: connections (SPEC §2.3, §6.3, §6.4, §6.7, §7.1), new in v0.4.

The first checks need no connected service: what discovery reveals, and what a
server does with a scope for a connection that is not there. Checks that need a
connection find it in tools/list (the `pcp.connection` member of a tool's
`_meta`) or take its id from --connection; without one they skip.
"""
import copy

from ..registry import Skip, check
from .oauth_flow import _authorize_raw, _auto

DATA_VALUES = ("live", "kept")


def _absent_scope(t):
    """A conn.<id> scope for a connection no context has: the id is made for this run."""
    return f"conn.pcpconf{t.run_id}:read"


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
        rec.skip("CONN-01", f"the context is {kind!r}, not personal")
    if kind == "work":
        rec.expect("CONN-02", not shown, f"the work context document carries {', '.join(shown)}",
                   "neither connections nor profile_extensions")
    else:
        rec.skip("CONN-02", f"the context is {kind!r}, not work")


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
        rec.skip("CONN-03", "no document carries connection_types")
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


@check("CONN-07", "CONN-08", "CONN-09", needs=("a server hook to add and remove a connection",))
def connection_lifecycle(t, rec):
    # Adding, enabling, removing and relinking a connection while a grant exists
    # needs a test hook no server offers yet; the suite does not drive a
    # connected service's sign-in. Kept as a check so coverage stays honest.
    raise Skip("needs a way to add and remove a connection during the run; check by hand meanwhile")


@check("CONN-04", "CONN-11", "CONN-26")
def connection_tools(t, rec):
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
        rec.skip("CONN-11", "no connection tools")
        if data is None or data in DATA_VALUES:
            rec.skip("CONN-26", "no connection tools to compare with connection_data")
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


@check("CONN-13", "CONN-17", "CONN-28", needs=("a test connection the suite can call",))
def connection_calls(t, rec):
    # These need a connection whose tools the suite can call safely: one that
    # needs the person's action (action_required), one whose results it can
    # inspect for framing, and one that syncs kept pages. A test connection
    # for the reference server is planned with suite 0.4.
    raise Skip("needs a test connection the suite can call; none is defined yet")
