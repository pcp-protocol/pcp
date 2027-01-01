<div align="center" markdown="1">

<img src="assets/banner.svg" alt="PCP, the Portable Context Protocol: portable AI context behind one URL you control" width="100%">

<p>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md"><img src="https://img.shields.io/badge/spec-v0.4--rc1-C8341C?style=flat-square&labelColor=17130E" alt="Spec v0.4, release candidate 1"></a>
  <a href="#status"><img src="https://img.shields.io/badge/status-release%20candidate-8A7F6C?style=flat-square&labelColor=17130E" alt="Release candidate, open for comment"></a>
  <a href="https://github.com/pcp-protocol/pcp/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/pcp-protocol/pcp/check.yml?branch=main&style=flat-square&labelColor=17130E&label=conformance%20suite" alt="Conformance suite on the reference server"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/built%20on-MCP%20·%20OAuth%202.1%20·%20Markdown-C8341C?style=flat-square&labelColor=17130E" alt="Built on MCP, OAuth 2.1 and Markdown"></a>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-6F6657?style=flat-square&labelColor=17130E" alt="Apache 2.0"></a>
</p>

<div class="pcp-lang" markdown="1">

**English** · [Español](es/index.md) · [Deutsch](de/index.md) · [Français](fr/index.md) · [日本語](ja/index.md) · [한국어](ko/index.md)

</div>

# Portable Context Protocol

**An open protocol for AI context you own.**

Your profile, your memory, your connections, behind one URL you control,<br>usable by any AI assistant, on any device, from any vendor.

[Read the spec](SPEC.md) · [Conformance suite](https://github.com/pcp-protocol/pcp/tree/main/conformance) · [Schemas](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) · [Implementations](#implementations) · [Roadmap](ROADMAP.md) · [Get involved](#get-involved)

</div>

**15** standard MCP tools · **292** testable requirements · **3** context kinds · **1** URL · **0** new transports

PCP is open and independent. It belongs to no company or product. Anyone can implement it, free, for any purpose, without asking. Changes are proposed and decided in public; see [`GOVERNANCE.md`](GOVERNANCE.md).

---

## The problem

Every AI assistant is building a memory of you. Each one keeps it in its own silo. What Claude knows about you, ChatGPT doesn't. What your coding agent learned last week, your phone's assistant has never seen. And when you leave a provider, your context stays behind.

Email solved this decades ago: open protocols meant you could pick any client and any server, and move between them. **PCP does the same for AI context.**

## How it works

> Open any MCP-enabled assistant. Paste your context URL. Choose what to share on one consent screen. The assistant now knows your preferences and history, and you can revoke it, audit it, or take it elsewhere at any time.

A PCP server announces itself at a well-known URL:

```http
GET /.well-known/pcp.json
```

```json
{
  "pcp_version": "0.4",
  "kind": "personal",
  "controller_type": "human",
  "mcp_endpoint": "https://ctx.example.com/mcp",
  "resource_metadata": "https://ctx.example.com/.well-known/oauth-protected-resource/mcp",
  "connection_types": ["notes", "mail"],
  "features": ["changes"],
  "export": true,
  "encryption": { "key_custody": "user", "readable_by": ["principals", "host_in_request"] }
}
```

Any MCP client can then use the standard tools (`context_brief`, `profile_get`, `memory_search`, `memory_write` and more), limited to the scopes you granted. A coding assistant gets `memory:read`; it never sees `profile.health` unless you say so.

## Isn't MCP enough?

MCP is how an AI calls a tool. Any client can call any server's tools, and the model adapts to whatever schema it finds. PCP doesn't change that call. It covers what MCP leaves open:

- **Moving.** Export a whole context from one server and import it into another, in an archive anyone can check (SPEC §8). MCP says nothing about the data at rest.
- **Permissions.** The same scopes, partitions, sensitivity and review on every server (SPEC §5, §7), so you can give a third-party agent part of your memory and know exactly what it can read.
- **Same meaning everywhere.** A memory page carries its type, review state and dates on every server, so an agent that knows PCP doesn't relearn each tool.

MCP is the plug. PCP is what the data means, who can read it, and how it moves.

## Try it in two minutes

Run the reference server and the full conformance suite against it, on your own machine:

```bash
git clone https://github.com/pcp-protocol/pcp && cd pcp
python3 -m venv .venv && . .venv/bin/activate
pip install -r conformance/requirements.txt
conformance/run-reference.sh .venv/bin/python
```

It starts a small in-memory v0.4 server with a personal, a work and a team context, checks all three, then checks eleven deliberately broken builds and expects each one to fail. Then point the suite at your own server. It is read-only by default:

```bash
cd conformance
python3 -m pcp_conformance run --endpoint https://ctx.example.com/mcp
```

Python 3.10 or later. Every result names the requirement id it checks, so a report reads as "AUTH-25 pass, SEC-10 fail". See the [conformance suite](https://github.com/pcp-protocol/pcp/tree/main/conformance) for the options that allow writes, OAuth and archive checks.

## What the spec defines

PCP is a small specification built entirely on standards you already use: [MCP](https://modelcontextprotocol.io), OAuth 2.1 and plain Markdown. A context can belong to one person (`personal`), to one person's working life (`work`), or to a group of people and agents (`team`).

### 01 · Discovery

One JSON document at `/.well-known/pcp.json` says which version a server speaks, what kind of context it serves, where its MCP endpoint is, which optional features it uses, which types of connection the host offers, and who can read the data. What a person linked to a personal context is not in it: that is personal data. A host can serve many contexts; a client is bound to one per grant. _SPEC §2_

### 02 · Authorization and consent

Current MCP authorization on OAuth 2.1: protected resource metadata, client registration, audience-bound tokens, step-up when a tool needs more scope, and one consent screen where the person picks what to share, category by category. Organizations can manage sign-in for work contexts. _SPEC §3_

### 03 · Profile

A structured `profile.core` for a person and `profile.team` for a team, plus extension namespaces such as `pcp.health`. Sensitive namespaces carry their own scopes, so granting one never grants the others. _SPEC §4_

### 04 · Memory

Long-term memory as Markdown pages with YAML frontmatter, at paths a person can read. Partitions keep parts of a team context apart, review lets a team approve what agents propose, and retrieval rules say what search must return. Readable on its own, without any server. _SPEC §5_

### 05 · One tool surface

Fifteen standard tools, each with an input and output schema, a title and annotations, so every client sees the same surface on every server.

| Read | Write | Govern |
|---|---|---|
| `context_brief` · `profile_get` · `memory_search` · `memory_read` · `memory_list` · `memory_changes` · `partition_list` | `profile_update` · `memory_write` · `memory_propose` | `review_list` · `review_resolve` · `audit_list` · `export_create` · `erase_request` |

_SPEC §6 · [`tools.schema.json`](https://github.com/pcp-protocol/pcp/blob/main/schemas/0.4/tools.schema.json)_

### 06 · Scopes, delegation and audit

A scope grammar with a clear hierarchy and safe defaults, partition access for teams, agents acting for a person with that person named, and an access log the person can read. _SPEC §7_

### 07 · Export, import and erasure

Full export is required for conformance, in an archive with a checkable manifest. Import has defined rules for conflicts and custody. Erasure leaves a receipt that never contains what was erased. Switching hosts is export plus import. _SPEC §8_

### 08 · Honest encryption claims

A small vocabulary for who holds the keys and who can read the data (`key_custody`, `readable_by`), declared in discovery and carried into every archive. "Encrypted" means something checkable, not a marketing word. _SPEC §2.4, §8.4_

## Principles

- **You own your context.** Full export and import are required for conformance. A server that can't hand your data back isn't a PCP server.
- **Consent by category, not all-or-nothing.** Health, legal, family and financial data live in separate namespaces with their own OAuth scopes.
- **One URL, any client.** If it speaks MCP, it can use your context. No SDK, no new transport.
- **Run it anywhere.** Your laptop, a Raspberry Pi next to a local LLM, a home server, a hosting provider. The wire format is identical, so switching hosts is export + import.
- **Honest claims.** Terms like "encrypted" and "exportable" are defined by the spec and checkable, not marketing.
- **Vendor-neutral by design.** Nothing in the spec may require a specific cloud, database, model provider or company. No implementation is privileged.

## Status

**v0.4, release candidate 1 (v0.4-rc1).** v0.4 gives connections their rules: what discovery reveals, stable ids, an error for a connection that needs the person, and what a host may keep. It also adds key custody per partition, a change feed, pages that further partitions can read, reference imports, and a defined meaning for `pcp_version`. The candidate is open for comment for at least 14 days before it is tagged. The [release notes](docs/release-notes-0.4.md) say what is new, and [SPEC Appendix C](SPEC.md#appendix-c-migrating-from-v03-informative) says what a v0.3 server or client changes.

v0.3 is the released version, and the first one independent implementations can build against and test each other with: pin the [`v0.3`](https://github.com/pcp-protocol/pcp/tree/v0.3) tag for it. PCP is pre-1.0, so a later v0.x may still change things, with migration notes.

This is the right time to shape the protocol. Early feedback changes the spec; later feedback changes v2.

What comes next, version by version: [`ROADMAP.md`](ROADMAP.md).

## Implementations

Anyone can build a PCP server or client. Listing is open to every implementation, open source or commercial, self-hosted or hosted, and is never an endorsement. Building one? Open a PR to add it.

No implementation claims conformance yet. The [conformance suite](https://github.com/pcp-protocol/pcp/tree/main/conformance) checks a server against every requirement in [`docs/conformance.md`](docs/conformance.md), and SPEC §10 says how to claim a profile.

| Project | Role | License | Status |
|---|---|---|---|
| [TomaTío](https://tomatio.ai) | **Reference implementation.** A WordPress plugin that gives teams of people and AI agents a shared memory; serves `team` contexts, with PCP export and import | Open source (GPL) | Implements v0.3 `team` contexts; v0.4 in progress; conformance not yet claimed |
| [MultiPass](https://multipass.host) | A hosted personal context: one person's memory and profile, reachable from any MCP client, with keys the person holds | Commercial, hosted | Serves v0.4 `personal` contexts; conformance not yet claimed |
| [Refugio](https://github.com/Phantazein-apps/refugio) | A local AI for the Mac (Ollama) that reaches your own tools over MCP | Open source (MIT) | PCP client planned; it connects only to local stdio MCP servers today, and networked contexts need Streamable HTTP with OAuth (SPEC §3) |

The reference implementation is the one maintainers test the spec against first. It is an implementation like any other: it does not own PCP, has no special standing in decisions, and nothing in the spec depends on it.

### Planned: fully local with PCP + Refugio

PCP is the *context* refuge; [Refugio](https://github.com/Phantazein-apps/refugio) is the *compute* refuge: a local LLM that keeps your data on your machine (web search and a cloud model are opt-in). Together they are meant to make a fully sovereign setup. None of it works end to end yet:

- **Refugio as a PCP client.** Refugio connects only to MCP servers it launches over stdio. A context reachable over a network, such as a hosted one, needs Streamable HTTP with OAuth (SPEC §3.1, §3.2), which Refugio does not implement yet. With it, your local model would get the same memory and profile as Claude on your phone.
- **A PCP server on the same machine.** The spec has a localhost profile (SPEC §9.4), and a runtime on your own device may serve a context over stdio (SPEC §3.1), so nothing would leave your device. Refugio does not host one yet.
- **Refugio's memory as a PCP context.** Refugio's memory backends (MemPalace, or a Markdown file in a private GitHub repository) do not use PCP's format, and Refugio has no export yet. Mapping them is open work.

## Supporters

You don't have to build anything to stand behind the idea. The [supporter statement](SUPPORTERS.md) is five commitments: people can leave at any time, the record of who wrote and approved what goes with them, they can move a part or the whole, formats are open and decided in public, and customers are chosen, not held.

Signing it says you agree. It is not a claim that your product implements PCP. To add your name, write to **join@portablecontextprotocol.org** or open a pull request on [`SUPPORTERS.md`](SUPPORTERS.md).

## Get involved

- **Read the spec**: [`SPEC.md`](SPEC.md). Section 11 lists open questions.
- **Pick something from the roadmap**: [`ROADMAP.md`](ROADMAP.md) lists what each version needs. Issues labelled [`good first issue`](https://github.com/pcp-protocol/pcp/labels/good%20first%20issue) are small and self-contained.
- **Open an issue**: design questions, gaps, things that don't fit your use case.
- **Follow the work**: [the project board](https://github.com/orgs/pcp-protocol/projects/1) shows every roadmap issue and its status.
- **Ask or discuss**: questions and ideas that are not yet an issue belong in [Discussions](https://github.com/pcp-protocol/pcp/discussions).
- **Build an implementation**: a server, a client, an importer, a conformance test. Running code carries the most weight. Open an issue so we can test interop together.
- **Host it**: if you run a hosting platform, PCP is designed to be offered alongside email, storage and websites: one context per customer, standard export, no lock-in. We want to hear what you need from the spec.
- **Write an extension**: new profile namespaces and connections: see [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions).
- **Harden it**: [`SECURITY.md`](SECURITY.md) is meant to be community-owned. Field reports from self-hosters are especially welcome.

See [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) for how to help and [`GOVERNANCE.md`](GOVERNANCE.md) for how changes are decided. Everyone taking part follows the [code of conduct](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md).

## Repository layout

| Path | Contents |
|---|---|
| [`SPEC.md`](SPEC.md) | The protocol specification |
| [`ROADMAP.md`](ROADMAP.md) | What each version needs, and where to help |
| [`schemas/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.4) | JSON Schemas for v0.4: discovery, protected resource metadata, profiles and extension namespaces, memory page frontmatter, tools, connections, audit entries, export manifest, erasure receipts. [`schemas/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/schemas/0.3) keeps the schemas of v0.3, unchanged |
| [`examples/0.4/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.4) | Examples that validate against the schemas (`invalid/` ones must fail). [`examples/0.3/`](https://github.com/pcp-protocol/pcp/tree/main/examples/0.3) keeps those of v0.3 |
| [`scripts/validate_schemas.py`](https://github.com/pcp-protocol/pcp/blob/main/scripts/validate_schemas.py) | Checks every schema, example and example archive (`pip install jsonschema pyyaml`) |
| [`conformance/`](https://github.com/pcp-protocol/pcp/tree/main/conformance) | The conformance suite, its reference server, and the archive checker |
| [`extensions/`](https://github.com/pcp-protocol/pcp/tree/main/extensions) | Extension namespace registry and authoring guide |
| [`docs/`](https://github.com/pcp-protocol/pcp/tree/main/docs) | The conformance requirements, the [release notes for v0.4](docs/release-notes-0.4.md), the [errata](docs/errata.md), and informative guides: [connecting a client](docs/connect-a-client.md), interop with other memory formats, management API, networking, profile bootstrap, style profiles |
| [`SECURITY.md`](SECURITY.md) | Threat model and best practices for self-hosters and hosts |
| [`CONTRIBUTING.md`](https://github.com/pcp-protocol/pcp/blob/main/CONTRIBUTING.md) | How to help |
| [`GOVERNANCE.md`](GOVERNANCE.md) | How spec changes are proposed and decided |
| [`CODE_OF_CONDUCT.md`](https://github.com/pcp-protocol/pcp/blob/main/CODE_OF_CONDUCT.md) | How we treat each other |

## License

Specification text, schemas and examples are licensed under [Apache 2.0](https://github.com/pcp-protocol/pcp/blob/main/LICENSE). Anyone may implement PCP, free of charge, for any purpose. Any implementation that passes the conformance requirements may say it implements PCP; no one may imply the project endorses their product.

## Governance

PCP is developed in the open by its contributors, in the [`pcp-protocol`](https://github.com/pcp-protocol) organization. Decisions are made in public issues and pull requests, on technical merit. No company or implementation has special standing, and none is the "official" one. [`GOVERNANCE.md`](GOVERNANCE.md) has the details.

---

<p align="center">
  <em>Your context, behind one URL you control.</em><br><br>
  <a href="https://github.com/pcp-protocol/pcp/blob/main/SPEC.md">Spec</a> ·
  <a href="https://github.com/pcp-protocol/pcp/tree/main/conformance">Conformance</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/ROADMAP.md">Roadmap</a> ·
  <a href="https://pcp-protocol.github.io/pcp/">Website</a> ·
  <a href="https://github.com/pcp-protocol/pcp/issues">Issues</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/GOVERNANCE.md">Governance</a> ·
  <a href="https://github.com/pcp-protocol/pcp/blob/main/LICENSE">Apache 2.0</a>
</p>
