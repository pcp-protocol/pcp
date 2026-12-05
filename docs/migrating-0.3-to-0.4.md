# Migrating from v0.3 to v0.4 (draft)

Status: informative, and a draft. v0.4 is not released. This page collects
what each change proposed for v0.4 asks of an existing v0.3 server or
client. Every row links the pull request that proposes it. A row marked
"proposed" is still open for comment and can change or be dropped; only a
merged change is part of v0.4. Where this page and
[`SPEC.md`](../SPEC.md) disagree, `SPEC.md` wins.

Before a release candidate, these notes become an appendix of the
specification ([#51](https://github.com/pcp-protocol/pcp/issues/51)).

## How to read it

Find the sections that describe your implementation. Each row says what
changes, who has to act, and what to do. "Nothing" means a v0.3
implementation keeps working unchanged.

## Every server

| Change | Who acts | What to do | State |
|---|---|---|---|
| A page that another approved page supersedes is left out of `memory_search` and `context_brief` by default ([#102](https://github.com/pcp-protocol/pcp/pull/102)) | Every server | Apply the `supersedes` relation in retrieval. Refuse a write that adds the relation to a target that is missing or that the caller cannot write. Check pages that already carry the relation, for example from imports: their targets start to be hidden | Proposed, draft |
| The protected resource metadata names the context document in `pcp_context` ([#106](https://github.com/pcp-protocol/pcp/pull/106), errata E-09) | Every server | Add the member to a document you already serve | Proposed |
| A grant's scopes can be reduced without a new consent ([#82](https://github.com/pcp-protocol/pcp/pull/82)) | Servers that offer it (SHOULD) | Check scopes on each request against the grant as it stands, not only against the token. Servers with self-contained tokens meet the 5 minute bound as they do for revocation | Proposed |
| A change feed, `memory_changes` ([#93](https://github.com/pcp-protocol/pcp/pull/93)) | Nothing | The tool and its `changes` feature are optional | Proposed |
| Schemas for `pcp.residency`, `pcp.legal`, `pcp.family`, `pcp.finance` and `pcp.home` ([#108](https://github.com/pcp-protocol/pcp/pull/108)) | Nothing | The namespaces were reserved and empty. A server may now offer them | Proposed |

## Servers with connections

| Change | Who acts | What to do | State |
|---|---|---|---|
| A personal context's document no longer lists `connections` or `profile_extensions` ([#71](https://github.com/pcp-protocol/pcp/pull/71)) | Servers that list them | Drop both from personal context documents (SHOULD for work contexts). Team contexts are unchanged | Proposed |
| A `conn.<id>` scope is granted only for a connection that is present and enabled ([#72](https://github.com/pcp-protocol/pcp/pull/72)) | Servers that grant other `conn` scopes, or fail the whole request for one | Drop such a scope and grant the rest. A grant no longer gains a connection that was linked after consent | Proposed |
| Stable connection ids, and several connections of one type ([#73](https://github.com/pcp-protocol/pcp/pull/73)) | Servers whose tool titles do not name the connection's label; restores that drop connections | Name the label in each connection tool's title. Never reuse an id a grant still names. On restore, recreate each connection under its archived id, not authorized | Proposed |
| The error code `action_required` ([#74](https://github.com/pcp-protocol/pcp/pull/74)) | Servers that answer `internal`, or pass on the source's error text, when a connection needs the person | Answer `action_required` with the connection id and none of the source's text | Proposed |
| The host writes connection tool titles and descriptions ([#75](https://github.com/pcp-protocol/pcp/pull/75)) | Hosts that relay a source's tool list as it is | Write your own names, titles and descriptions per type of connection. Keep a source's destructive tools off until the person turns them on | Proposed |
| Copies a host keeps of connection data are content ([#76](https://github.com/pcp-protocol/pcp/pull/76)) | Hosts that cache, index or sync connection data | Bring those copies under the context's custody, export and erasure, or stop keeping them. Under `user` custody this rules out a background sync with host-held keys | Proposed |
| Each connection declares its data mode, `live` or `kept` ([#94](https://github.com/pcp-protocol/pcp/pull/94)) | Hosts that keep connection data | Declare `kept`, store what other tools can return as reference pages or marked records, audit each sync run, and offer deletion when a connection is removed. Hosts that keep nothing declare `live` | Proposed |

## Servers with partitions

| Change | Who acts | What to do | State |
|---|---|---|---|
| A page can give further partitions read access, `also_in` ([#101](https://github.com/pcp-protocol/pcp/pull/101)) | Servers with the `partitions` feature | Accept and store the key. Change the access check, in the data query itself, to "the caller reads the owner partition or one of the further partitions" | Proposed |
| Key custody per partition ([#91](https://github.com/pcp-protocol/pcp/pull/91)) | Nothing for contexts with one custody | Keep the context's declaration at the widest case. A partition under stronger custody may now declare it | Proposed |
| Sealed partitions in organization-controlled contexts ([#92](https://github.com/pcp-protocol/pcp/pull/92)) | Organization-controlled contexts that let a member seal a partition to keys only that member holds | Add a copy of the key held under the controller, or stop offering it | Proposed |

## Servers that declare `device` custody

| Change | Who acts | What to do | State |
|---|---|---|---|
| V5: a grant takes effect only once a principal approves it on a device ([#89](https://github.com/pcp-protocol/pcp/pull/89)) | Servers where a host-run authorization server issues tokens the device accepts | Have the device runtime verify every token against the grant the principal approved, or declare `host` custody | Proposed |
| What counts as a principal's device ([#90](https://github.com/pcp-protocol/pcp/pull/90)) | Servers whose device runtime runs on a machine the host operates or rents out | Declare `user` custody if its rules hold, otherwise `host` | Proposed |
| Sealed pages over MCP ([#96](https://github.com/pcp-protocol/pcp/pull/96)) | Nothing for servers that hold no page they cannot read | Servers that hold such pages get one standard shape for them | Proposed, draft |
| Key distribution between devices ([#98](https://github.com/pcp-protocol/pcp/pull/98)) | Servers that serve sealed pages | See the pull request: it builds on #96 and its note is not written yet | Proposed, draft |

## Export and import

| Change | Who acts | What to do | State |
|---|---|---|---|
| A schema for `connections/<id>.json` ([#77](https://github.com/pcp-protocol/pcp/pull/77)) | Exporters that add top-level members, nest objects in `settings`, or name a setting like a credential | Keep to the schema. Archives that already follow SPEC §8.5 validate unchanged | Proposed |
| Reference imports, `import_as` ([#81](https://github.com/pcp-protocol/pcp/pull/81)) | Servers that offer whole-import approval | Keep it as `approved`, and add `reference` (SHOULD). A reference import never revises or replaces existing pages | Proposed |
| Archives of contexts with partitions carry `also_in` ([#101](https://github.com/pcp-protocol/pcp/pull/101)) | Importers | Keep the key on restore | Proposed |

## Clients

A v0.3 client keeps working against a v0.4 server. These are the places
where it sees something new:

| Change | What a client sees | What to do |
|---|---|---|
| New error codes: `action_required` ([#74](https://github.com/pcp-protocol/pcp/pull/74)), `cursor_expired` ([#93](https://github.com/pcp-protocol/pcp/pull/93)) | A code outside the v0.3 list, and for `action_required` an extra `connection` member | Treat a code you do not know as a failure of that call. A client that validates results against the v0.3 error schema must stop rejecting them |
| Personal contexts no longer list connections or extensions in discovery ([#71](https://github.com/pcp-protocol/pcp/pull/71)) | `connections` and `profile_extensions` are absent | Ask for `conn.<id>` and `profile.<ns>` scopes without the lists, and learn connections from `tools/list` after authorization |
| `conn` scopes for connections that are not there are dropped ([#72](https://github.com/pcp-protocol/pcp/pull/72)) | A narrower `scope` in the token response than requested | Read `scope` in every token response |
| Narrowed grants ([#82](https://github.com/pcp-protocol/pcp/pull/82)) | A call that worked now gets `403` with `insufficient_scope` | Handle step-up as before |
| Superseded pages are left out by default ([#102](https://github.com/pcp-protocol/pcp/pull/102)) | Fewer results | Clients that resolved `supersedes` themselves keep working. Pass `include_superseded` to see them |
| Sealed pages ([#96](https://github.com/pcp-protocol/pcp/pull/96)) | Pages without a path or a body | Tell the person that some pages are sealed |
| `pcp_context` in the protected resource metadata ([#106](https://github.com/pcp-protocol/pcp/pull/106)) | A new member | Use it to find the context document before consent |

## Order

Some of the proposed changes build on others, and are merged in that order:

- [#91](https://github.com/pcp-protocol/pcp/pull/91) before
  [#92](https://github.com/pcp-protocol/pcp/pull/92).
- [#96](https://github.com/pcp-protocol/pcp/pull/96) after #91 and
  [#93](https://github.com/pcp-protocol/pcp/pull/93), then
  [#98](https://github.com/pcp-protocol/pcp/pull/98).
- The schemas for the five profile namespaces ([#108](https://github.com/pcp-protocol/pcp/pull/108)) after
  [#77](https://github.com/pcp-protocol/pcp/pull/77).

## Not yet covered

- The wire version: when a server says `"pcp_version": "0.4"` in
  discovery, and what a v0.3 client that checks the value should do.
  Proposed in [#110](https://github.com/pcp-protocol/pcp/pull/110): a
  server emits `"0.4"` only when it meets all of v0.4, and a client does
  not refuse a later version.
- The requirement ids for the new rules. They come with the connections
  requirement family
  ([#41](https://github.com/pcp-protocol/pcp/issues/41)) and the v0.4
  requirement list.
