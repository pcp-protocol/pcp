# PCP v0.4, release candidate 1 (v0.4-rc1)

Status: release candidate, open for comment. Per
[`GOVERNANCE.md`](../GOVERNANCE.md), a release candidate is announced in an
issue at least 14 days before the version is tagged. Until the tag, v0.3 is
the released version. Comments go in the issue that announces the
candidate, or in a new issue.

The text is [`SPEC.md`](../SPEC.md). Where these notes and `SPEC.md`
disagree, `SPEC.md` wins.

## What is new

**Connections.** v0.3 named connections and left most of their behavior
open. v0.4 closes that.

- The public discovery document of a personal context no longer lists what
  the person linked. A host may list the types of connection it offers to
  everyone (SPEC §2.3).
- A `conn.<id>` scope is granted only for a connection that is present and
  enabled. A scope for a connection that is not there is dropped, and the
  rest of the request is granted (SPEC §7.1).
- Connection ids are stable, and a context can have two connections of the
  same type (SPEC §6.4).
- A connection that needs the person answers with a new error code,
  `action_required`, and never passes on what the source returned
  (SPEC §6.3).
- The host writes the titles and descriptions of connection tools. It does
  not pass on text from the connected service (SPEC §6.4).
- Each connection is `live` or `kept`. What a host keeps from a connection
  is content: it is covered by key custody, export and erasure
  (SPEC §6.7, §9.1.1).
- Connections in an export archive have a schema (SPEC §8.5).
- One vocabulary: connection, source, client (SPEC §1).

**Key custody and sealed partitions.**

- Under `device` custody, a grant counts only once a principal approves it
  on one of their devices (V5), so a host cannot issue itself a token. The
  text also says what counts as a principal's device (SPEC §9.1.4).
- A partition can have its own key custody, so one partition can be sealed
  while the rest of the context stays readable by the host
  (SPEC §2.4, §9.1.9).
- In a context an organization controls, the keys of a sealed partition are
  held under the controller (SPEC §9.2.5).

**A change feed.** A context that declares the `changes` feature offers a
new tool, `memory_changes`. A client that keeps its own copy asks what
changed since its last sync, removals included. A cursor the server can no
longer honor gets the new error code `cursor_expired` (SPEC §5.8).

**Further partitions.** A page keeps one owner partition and can give
further partitions read access with `also_in` (SPEC §5.3, §7.3).

**Reference imports.** A bulk import from another tool can land as
reference pages, and does not have to become hundreds of proposals to
review. The import request says so with `import_as` (SPEC §8.7.3).

**Narrowing a grant.** A controller can reduce the scopes or partitions of
a grant without a new consent (SPEC §3.4 item 10).

**`pcp_context`.** The protected resource metadata names the context
document. A client that was given only the endpoint URL can now find the
document before consent, on any host (SPEC §2.5, §3.2).

**Versions.** `pcp_version` has a defined meaning. A server emits `"0.4"`
only when it meets all of v0.4. A client does not refuse a later version.
A release leaves clients of the previous version working (SPEC §2.6).

**Extension schemas.** The five reserved profile namespaces have schemas:
`pcp.residency`, `pcp.legal`, `pcp.family`, `pcp.finance` and `pcp.home`
(SPEC §4.5, [`extensions/`](../extensions/)).

**Schemas and examples.** [`schemas/0.4/`](../schemas/0.4/) is the full
schema set of v0.4, with examples in [`examples/0.4/`](../examples/0.4/).
New in it: schemas for a connection in an archive and for the protected
resource metadata. The v0.3 set stays in `schemas/0.3/`, unchanged.

**Suite 0.4.** [`docs/conformance.md`](conformance.md) lists 292
requirements, 95 of them new in v0.4. The suite checks v0.4 by default and
still checks a v0.3 server. It validates documents against the schema set
of the version it checks. The reference server is a v0.4 server, and the
suite passes on it in CI. Standard tools: 15, with `memory_changes`.

## What moved to v0.5

These were proposed for v0.4 and are not in it, because nothing runs them
yet:

- Sealed pages: a shape for pages the server stores and cannot read
  ([#86](https://github.com/pcp-protocol/pcp/issues/86)).
- Key distribution: how a new device gets the keys of sealed pages
  ([#95](https://github.com/pcp-protocol/pcp/issues/95)).
- Supersession: a defined effect for the `supersedes` relation
  ([#42](https://github.com/pcp-protocol/pcp/issues/42)).
- The shared documents and handoffs slots, `doc` and `handoff`
  ([#49](https://github.com/pcp-protocol/pcp/issues/49),
  [#50](https://github.com/pcp-protocol/pcp/issues/50)).

Sender-constrained tokens (DPoP), signed manifests, a custody value for
attested enclaves and a standard management surface were open questions of
v0.3. They are planned for v0.5 too. [`ROADMAP.md`](../ROADMAP.md) has the
list.

## What breaks

A v0.3 client keeps working against a v0.4 server. A v0.3 server has work
to do before it emits `"0.4"`.
[SPEC Appendix C](../SPEC.md#appendix-c-migrating-from-v03-informative)
lists every change, who has to act, and what to do. The changes most
servers will meet:

- Add `pcp_context` to the protected resource metadata.
- Drop `connections` and `profile_extensions` from the discovery document
  of a personal context.
- Stop accepting the v0.2 dotted tool names (`memory.search`) in
  `tools/call`. v0.3 allowed them and said the allowance ends in v0.4.
- With connections: grant `conn.<id>` scopes only for connections that are
  there, answer `action_required`, write your own tool titles, and declare
  each connection `live` or `kept`.
- With partitions: accept `also_in`, and check it in the data query.
- Under `device` custody: meet V5, or declare another custody.

Clients see two new error codes, `action_required` and `cursor_expired`,
and `"pcp_version": "0.4"`. A client that validates against the v0.3
schemas must not reject a document or a result for those values.

v0.4 has no change that is known to break a v0.3 client
(SPEC §2.6 item 6).

## Try it

```bash
git clone https://github.com/pcp-protocol/pcp && cd pcp
python3 -m venv .venv && . .venv/bin/activate
pip install -r conformance/requirements.txt
python3 scripts/validate_schemas.py
conformance/run-reference.sh .venv/bin/python
```

To check your own server, see the
[suite README](../conformance/README.md).

## Since the candidate

Fixes from the first outside review
([#121](https://github.com/pcp-protocol/pcp/issues/121#issuecomment-7929352816)),
by Lucas Bailey (WhiteMagic Labs). No requirement changed.

- **Schemas** now reject three records the text already ruled out: a page
  with `review.rejected` whose state is not `rejected` (SPEC §5.4); an
  erasure receipt whose `status` contradicts its `propagation`, or with a
  pending store and no `due_by` (SPEC §8.9.3); and a `principal` erasure
  receipt with a `subject_digest`.
- **Suite:** on a server with `review`, proposals are now checked against
  requirements that so far were checked on pages only: SCOPE-02, MEM-04,
  MEM-21 and TOOL-06. A server that passed them before can fail them now.
- **Reference server:** the review tools apply the sensitivity gate, keep
  earlier approvals, refuse to approve a rejected or outdated revision, and
  return what the `review_list` schema asks for.
- **Text:** SPEC §5.4 item 4 and §8.7.3 item 6 each gain a clarifying
  sentence.

## What happens next

The candidate stays open for comment for at least 14 days. Editorial fixes
can land in that time. A change to a rule needs its own comment period, as
`GOVERNANCE.md` says.

Two implementations are running the suite against the candidate, and
between them they cover most of the requirements that are new in v0.4.
Some connection checks and `device` custody have so far run only against
the reference server. The tag waits until at least one real implementation
has run each new requirement with the suite, as the
[roadmap](../ROADMAP.md) says. If you maintain a server, a run against the
candidate and a comment with the report is the most useful help. Then v0.4
is tagged and published with these notes.
