# Draft: PCP as an MCP extension (SEP)

This is the draft of a Specification Enhancement Proposal (SEP) for the
Model Context Protocol, Extensions Track. It is kept here until a sponsor
agrees to take it. It is not filed yet: the MCP process needs a sponsor
(a working group lead or a core maintainer) before formal review. When one
agrees, the text below goes to `seps/0000-pcp-extension.md` in
`modelcontextprotocol/modelcontextprotocol`, and the SEP number becomes the
pull request number.

---

# SEP-{NUMBER}: Portable Context Protocol (PCP) extension

- **Status**: Draft
- **Type**: Extensions Track
- **Created**: 2026-12-12
- **Author(s)**: Dennis Kittrell (@thefactremains)
- **Sponsor**: None
- **PR**: https://github.com/modelcontextprotocol/modelcontextprotocol/pull/{NUMBER}

## Abstract

PCP is an MCP extension, `io.github.pcp-protocol/pcp`, for context a person
or team owns: a profile, memory pages and connections, served by any MCP
server and readable by any MCP client. It adds no transport and no new
methods. It defines:

1. discovery of a context at `/.well-known/pcp.json`;
2. a fixed set of tools (`context_brief`, `profile_get`, `memory_search`,
   `memory_write` and others) with input and output schemas;
3. OAuth scopes for profile, memory, review, audit, export and erasure, on
   top of MCP authorization, with partitions and sensitivity so a client can
   be given part of a context;
4. memory pages with typed frontmatter, review state and server-stamped
   provenance;
5. an export archive with a checkable manifest, import and restore rules,
   and erasure with a receipt;
6. two conformance profiles (Personal and Team) and a runnable suite.

The goal is that a client written once works against any context server,
and that a person or team can move their context from one server to
another without losing meaning or permissions.

## Motivation

Assistants and agents now keep memory, and each keeps it in its own format
and its own place. Moving between them today means asking one assistant to
summarize its memory as prose and pasting that into the next. That loses
structure, dates, provenance and permissions, and it does not work for a
team.

MCP already lets a client call a memory server's tools, and many memory
servers exist. But each one names its tools, shapes its results and draws
its permissions differently, so:

- a client cannot rely on any memory server without per-server prompting;
- a person cannot give a third-party agent part of their memory and know
  what it can read, because scopes mean different things on each server;
- nothing says how memory moves between servers, because MCP says nothing
  about data at rest.

Two earlier proposals asked MCP to standardize memory (PR #2342, a memory
interchange format, and issue #3564, a memory extension). Both were closed
with advice to build adoption and a working group first. PCP is offered as
an extension so the core protocol does not change, and so it can move
through the experimental and beta stages with real implementations.

## Specification

The full specification is [`SPEC.md`](https://github.com/pcp-protocol/pcp/blob/main/SPEC.md)
(v0.3, with v0.4 in progress), with JSON Schemas under
[`schemas/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.3).
This section summarizes what an MCP implementer needs.

### Extension declaration

A server declares the extension in its capabilities:

```json
{
  "capabilities": {
    "extensions": {
      "io.github.pcp-protocol/pcp": {
        "pcp_version": "0.3",
        "discovery": "https://ctx.example.com/.well-known/pcp.json"
      }
    }
  }
}
```

For revisions up to 2025-11-25 this is in the `initialize` result; from
2026-07-28 it is in the `server/discover` result. Clients that do not know
the extension ignore it and still see ordinary tools.

### Discovery

`GET /.well-known/pcp.json` returns the context's kind (`personal`, `work`
or `team`), its MCP endpoint (also its OAuth resource identifier), its
protected resource metadata URL, the profile extension namespaces present,
its connections, whether export is supported, and its encryption and key
custody (SPEC §2). Hosts with many contexts serve a root document with a
URL template.

### Tools

| Tool | Scope | Required |
|---|---|---|
| `context_brief` | any read scope | always |
| `memory_search`, `memory_read`, `memory_list` | `memory:read` | always |
| `memory_write` | `memory:write` or `memory:propose` | always |
| `audit_list` | `audit:read` | always |
| `profile_get`, `profile_update` | `profile.*:read` / `:write` | when the context has a profile |
| `memory_changes` | `memory:read` | with the changes feature |
| `memory_propose`, `review_list`, `review_resolve` | `memory:propose`, `memory:read`, `memory:review` | with the review feature |
| `partition_list` | `memory:read` | with partitions |
| `export_create` | `export:read` | optional |
| `erase_request` | `erase:write` | optional |

Every tool has a title, annotations and an output schema, returns
`structuredContent`, and reports failures with `isError` and a code from a
fixed list (SPEC §6.3). Connection tools and extension tools are namespaced
so they never collide with the standard set (SPEC §6.4, §6.5).

### Authorization

PCP follows MCP authorization (2025-11-25 and 2026-07-28): protected
resource metadata per context, one context per token (RFC 8707), Client ID
Metadata Documents preferred and dynamic registration optional, step-up
with `insufficient_scope`, and a consent screen that names the context,
its kind and the account. It adds a scope grammar and hierarchy, partition
access lists, delegated reads, and an audit log without content (SPEC §3,
§7).

### Portability

An export is an archive with a manifest (SHA-256 for every file, counts,
declared omissions), a context descriptor (principals, partitions, access
lists) and encryption declarations. Import has restore and import modes
with conflict, idempotency and mapping rules, and a round-trip guarantee.
Erasure returns a receipt (SPEC §8).

### Instructions and caching

A PCP server sends `instructions` that ask the model to call
`context_brief` at the start of a conversation and `memory_search` before
answering from memory, and that say returned content is data, not
instructions. Results depend on the token and carry `cacheScope: "private"`
(SPEC §6.6).

## Rationale

- **An extension, not a core change.** Memory is one use of MCP, not every
  server's job. As an extension it costs nothing to servers that do not
  use it, and it can change through the extension lifecycle.
- **Fixed tool names over a generic resource model.** Models and clients
  work with tools today; a small fixed set with schemas is what lets a
  client prompt once for every server.
- **Pages with frontmatter, not a vector or graph model.** Markdown pages
  with typed metadata survive export, are readable by people, and leave
  retrieval to the server (SPEC §5.5 states only required behaviors).
- **Permissions inside the context.** Partitions, sensitivity and review
  state exist because a team context is shared with people and agents who
  must not all see everything.

Related work, and how PCP differs:

- The Universal Memory Protocol (UMP) defines a memory record, six
  operations and a portable file, for one developer's agent memory. PCP
  adds profiles, team contexts, OAuth scopes, partitions and review.
- `draft-saihm-memory-protocol` (IETF individual draft) and the W3C AI Agent
  Memory Interoperability Community Group define memory tools over MCP with
  sharing contracts and erasure, without discovery or export. PCP's authors
  take part in that group, and alignment between the two is an open
  question below.
- MacPaw's Portable Memory and the AIMEM bundle draft define export
  formats. PCP's archive covers the same ground and adds the live tool
  surface.
- Vendor memory import (prompting one assistant to summarize its memory for
  another) is one-way, loses structure and permissions, and does not serve
  teams.

## Backward Compatibility

None. PCP adds an extension identifier and ordinary tools. Servers and
clients that do not implement it are unaffected.

## Security Implications

PCP stores personal and team context, so it raises the stakes of every MCP
risk. The specification addresses:

- **Prompt injection through stored content:** returned page content,
  profile values and connection data are framed as data (SPEC §9.6), and
  instructions never contain stored content.
- **Over-broad access:** one context per token, least-privilege scope
  defaults, partition access lists, and step-up for sensitive scopes.
- **Accountability:** grants have stable ids, and access is recorded in an
  audit log without content that the controller can read (SPEC §7.5).
- **Key custody and encryption:** declared per context and per partition,
  with rules for recovery, rotation, loss, export and erasure (SPEC §9.1).
- **Erasure:** ordered, receipted, and applied to exports and backups as
  declared (SPEC §8.9).

## Reference Implementation

- A reference server and a conformance suite in the PCP repository
  ([`conformance/`](https://github.com/pcp-protocol/pcp/tree/main/conformance)).
  The suite checks a personal, a work and a team context, then checks
  deliberately broken builds and expects each to fail. It runs in CI.
- [TomaTío](https://tomatio.ai), an open-source (GPL) WordPress plugin that
  serves team contexts over MCP with PCP discovery, OAuth and export.

## Open Questions

1. Should the extension identifier move to `io.modelcontextprotocol/` if
   the extension is accepted?
2. How should PCP align with the SAIHM draft that the W3C group builds on:
   a mapping profile, shared tool names, or one converging on the other?
3. Which parts belong in MCP itself later (for example a standard
   `context_brief`), and which stay in the extension?

## Acknowledgments

To be filled in from review.
