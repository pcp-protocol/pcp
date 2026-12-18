# PCP conformance requirements

Status: normative for the requirements it restates; it adds none. Where this
file and [`SPEC.md`](../SPEC.md) disagree, `SPEC.md` wins. SPEC §10 says how
a server claims conformance.

Every MUST and SHOULD of SPEC v0.4 that a server can be held to is listed
once, with a stable id: 292 requirements. The 95 that are new in v0.4 are
tagged `v0.4` (see Profile below); the other 197 are the requirements of
v0.3. This is the list for v0.4-rc1, the release candidate. The [conformance suite](../conformance/) cites these
ids in its results, and its coverage check fails if an id marked for the
suite has no test.

## How to read the tables

**Level.** `MUST` (also REQUIRED, MUST NOT) or `SHOULD` (also RECOMMENDED,
SHOULD NOT). A server that misses a SHOULD still conforms; the suite reports
it as a warning.

**Profile.** Which conformance profile (SPEC §10) the requirement belongs to:

- `all`: Personal and Team.
- `P`: Personal only. `T`: Team only.
- A feature name (`partitions`, `review`, `delegation`, `changes`), an optional tool
  (`export_create`, `erase_request`, `review_resolve`), `extensions`,
  `connections`, `user`, `device` (the custody declared), `org` (contexts
  an organization controls), `multi` (multi-context hosts), `local`
  (servers on the person's own machine), `routes` (contexts with
  `alternate_endpoints`): the requirement applies when the server uses it.
- `v0.4`: new in v0.4. A run for v0.4 includes it: that is the default,
  and what a server that announces 0.4 gets. A run for v0.3
  (`--pcp-version 0.3`, or a server that announces 0.3) leaves it out.

A claim is for one profile (SPEC §10.3). Its requirements are the rows marked
`all`, the rows marked with that profile's letter, and the feature rows the
context uses.

**Check.** How it is verified:

- `S`: the suite checks it black-box with one token or none.
- `S+`: the suite checks it but needs more than one token, a second context,
  or permission to write test data (`--allow-writes`).
- `A`: the archive checker checks it on an export archive
  (`python3 -m pcp_conformance archive <file>` from `conformance/`, or `scripts/validate_schemas.py`
  for the examples).
- `M`: a person checks it on the management surface or the consent screen,
  following the note.
- `R`: review evidence: documentation, code review or an operator's
  statement, as SPEC §9.1 describes.

## DISC: Discovery (SPEC §2)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| DISC-01 | MUST | The context document is served at `<context-base>/.well-known/pcp.json` (or `/.well-known/pcp.json` for a single-context server) | 2.1, 2.2 | all | S |
| DISC-02 | MUST | The context document validates against `discovery.schema.json` | 2.3 | all | S |
| DISC-03 | MUST | `pcp_version` is the version the server implements: `"0.4"` (`"0.3"` in a run for v0.3) | 2.3, 2.6 | all | S |
| DISC-04 | MUST | `controller_type` is present for `work` and is `human` for `personal` | 2.3 | all | S |
| DISC-05 | MUST | `export` is `true` only when the four commitments of §8.1 hold | 2.3, 8.1 | all | A |
| DISC-06 | MUST | Discovery documents contain no content and no personal data beyond the context URL | 2.3 | all | M |
| DISC-07 | MUST | A multi-context host serves a root document with `multi_context: true` and `context_url_template`, and without context fields | 2.2 | multi | S |
| DISC-08 | MUST | An unknown context's discovery URL gets HTTP 404 with a JSON body, never HTML or a redirect | 2.2 | multi | S |
| DISC-09 | MUST | `mcp_endpoint` equals the protected resource metadata's `resource` | 2.5 | all | S |
| DISC-10 | MUST | `resource_metadata` is the URL of that metadata | 2.5 | all | S |
| DISC-11 | MUST | `authorization_server`, if present, equals the metadata's one authorization server | 2.3, 2.5 | all | S |
| DISC-12 | SHOULD | `sse_endpoint` is not emitted | 2.3 | all | S |
| DISC-13 | MUST | Each alternate endpoint has its own context document and metadata, whose `resource` is that endpoint | 2.5, 9.8 | routes | S |
| DISC-14 | MUST | `conformance` lists a profile only when `export` is `true` and the claim rules of §10.3 hold | 10.3 | all | S |
| DISC-15 | MUST | The protected resource metadata's `pcp_context` is the URL of the context document, on the same origin as `resource`; the document there names this endpoint and this metadata | 2.5, 3.2 | all, v0.4 | S |

## AUTH: Transport and authorization (SPEC §3)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| AUTH-01 | MUST | Interoperates with MCP 2025-11-25 clients (`initialize` negotiation) | 3.1 | all | S |
| AUTH-02 | MUST | Interoperates with MCP 2026-07-28 clients (per-request `_meta`, `MCP-Protocol-Version`) | 3.1 | all | S |
| AUTH-03 | MUST | The same request gets the same answer with or without an MCP session | 3.1 | all | S |
| AUTH-04 | MUST | Streamable HTTP: POST answered with `application/json` or `text/event-stream`; the HTTP+SSE transport is not required or listed | 3.1 | all | S |
| AUTH-05 | MUST | Every non-loopback endpoint uses HTTPS | 3.1, 9.3 | all | S |
| AUTH-06 | MUST | A request whose `Origin` is not allowed gets 403; a request without `Origin` is allowed | 3.1, 9.3 | all | S |
| AUTH-07 | MUST | Protected resource metadata per context with `resource` = `mcp_endpoint`, exactly one `authorization_servers` entry, `scopes_supported` = the default grant without `offline_access`, `bearer_methods_supported: ["header"]` | 3.2 | all | S |
| AUTH-08 | MUST | The metadata is served at the path-suffixed well-known URL | 3.2 | all | S |
| AUTH-09 | MUST | On a multi-context host, an origin-root metadata document does not name a context, and origin-audience tokens are not accepted by contexts | 3.2 | multi | S |
| AUTH-10 | MUST | An unauthenticated MCP request gets 401 with `WWW-Authenticate: Bearer resource_metadata="..."`; never a redirect, login page, 200 or JSON-RPC error | 3.2 | all | S |
| AUTH-11 | SHOULD | The 401 challenge carries `scope` with the default grant | 3.2 | all | S |
| AUTH-12 | MUST | An invalid, expired, revoked or wrong-audience token gets 401 with `error="invalid_token"` | 3.2, 3.4 | all | S |
| AUTH-13 | MUST | Authorization server metadata (RFC 8414 or OIDC) at the probed location, `issuer` identical to the metadata's entry, `code_challenge_methods_supported: ["S256"]`, `token_endpoint_auth_methods_supported` including `none`, registration mechanisms advertised | 3.2 | all | S |
| AUTH-14 | MUST | Discovery and metadata documents: HTTP 200, `application/json`, no authentication, no redirects | 3.2 | all | S |
| AUTH-15 | SHOULD | Metadata allows cross-origin reads | 3.2 | all | S |
| AUTH-16 | MUST | Unknown paths under `/.well-known/` and `<context-base>/.well-known/` get HTTP 404 with a JSON body | 3.2 | all | S |
| AUTH-17 | MUST | At least one registration mechanism (CIMD, DCR or pre-registration) | 3.3 | all | S |
| AUTH-18 | SHOULD | CIMD supported and advertised (`client_id_metadata_document_supported`) | 3.3 | all | S |
| AUTH-19 | MUST | CIMD fetch hardening: https only, public addresses only, no redirects, size cap, `client_id` equals the URL, redirect URIs matched, fails closed | 3.3 | all | S+ |
| AUTH-20 | MUST | DCR, if offered: public clients, redirect URIs limited to https, loopback (any port) and optional private-use schemes | 3.3 | all | S |
| AUTH-21 | MUST | PKCE `S256` required for every client; authorization without a code challenge is refused | 3.4 | all | S |
| AUTH-22 | MUST | Exact redirect URI matching, except loopback ports; single-use authorization codes that expire within minutes | 3.4 | all | S |
| AUTH-23 | MUST | Tokens only in the `Authorization` header, never accepted from the URL | 3.4 | all | S |
| AUTH-24 | MUST | The `resource` parameter is accepted and each token is bound to exactly one context; unknown or multiple resources get `invalid_target` | 3.4 | all | S |
| AUTH-25 | MUST | A token for another context is rejected with 401 `invalid_token` | 3.4 | all | S+ |
| AUTH-26 | MUST | No token passthrough: tokens for other resources are never accepted or forwarded | 3.4 | all | R |
| AUTH-27 | MUST | Every grant has a stable grant id that survives refresh | 3.4 | all | M |
| AUTH-28 | MUST | Revoking a grant invalidates its access and refresh tokens at the MCP endpoint within 5 minutes | 3.4 | all | S+ |
| AUTH-29 | SHOULD | An RFC 7009 revocation endpoint is offered | 3.4 | all | S |
| AUTH-30 | MUST | Refresh tokens of public clients rotate on every use | 3.4 | all | S |
| AUTH-31 | SHOULD | Reusing a rotated refresh token revokes the grant | 3.4 | all | S |
| AUTH-32 | MUST | Refresh never widens a grant; a `scope` parameter can only narrow | 3.4 | all | S+ |
| AUTH-33 | SHOULD | Access tokens live at most one hour | 3.4 | all | S |
| AUTH-34 | SHOULD | `iss` in authorization responses, advertised with `authorization_response_iss_parameter_supported` | 3.4 | all | S |
| AUTH-35 | MUST | Tokens, codes and secrets stored only as hashes, never logged or exported | 3.4 | all | R |
| AUTH-36 | SHOULD | A call the token can never make gets 403 `insufficient_scope` naming every needed scope (or a `forbidden` result with `required_scopes`) | 3.5 | all | S+ |
| AUTH-37 | MUST | A missing right that depends on the object is never a 403 challenge | 3.5 | all | S+ |
| AUTH-38 | MUST | A tool left out of `tools/list` still gets the step-up answer when called, never "unknown tool" | 3.5 | all | S+ |
| AUTH-39 | MUST | The consent screen shows the client and the source of its name, the context with its kind and controller, the account, each scope in plain language and individually declinable, and what sensitive categories are not requested; declined scopes are never granted. With partitions it names the principal's partitions (SHOULD); under `user` custody it says what approving and revoking mean | 3.6 | all | M |
| AUTH-40 | MUST | No new grant without explicit approval, except organization policy for org-controlled contexts | 3.6, 3.7 | all | M |
| AUTH-41 | MUST | The consent page cannot be framed and is protected against CSRF | 3.6 | all | S |
| AUTH-42 | MUST | Organization policy never replaces consent for a personal context or a person-controlled work context | 3.7 | org | M |
| AUTH-43 | MUST | Over stdio, a runtime grants a configured scope set, records it as a grant and audits every call | 3.1 | local | M |
| AUTH-44 | MUST | An MCP request to an unknown context gets HTTP 404 with a JSON body, not a challenge | 3.2 | multi | S |
| AUTH-45 | SHOULD | The refresh-token lifetime is documented, and grants unused for a documented period (at most 90 days) end | 3.4 | all | R |

## PROF: Profile (SPEC §4)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| PROF-01 | MUST | `profile.core` supported for personal and work contexts and valid against its schema | 4.1 | P | S |
| PROF-02 | MUST | `profile.team`, if present, valid against its schema | 4.2 | T | S |
| PROF-03 | MUST | `profile_update` is an RFC 7396 merge patch; an invalid result changes nothing and returns `invalid_input` with violations | 4.3 | all | S+ |
| PROF-04 | MUST | Updates set `updated` and append a change-log entry (members, principal, client, time) | 4.3 | all | M |
| PROF-05 | MUST | An empty profile is returned as `"profile": null`, never a placeholder that fails the schema | 4.4 | all | S |
| PROF-06 | MUST | No extension data under `profile.core` or `profile.team` scopes | 4.6 | extensions | S+ |
| PROF-07 | MUST | Each extension can be enabled and disabled independently | 4.6 | extensions | M |
| PROF-08 | MUST | No data in a `pcp.*` namespace without a published schema | 4.6 | all | S |
| PROF-09 | MUST | Special-category namespaces encrypted at rest | 9.1.1 | extensions | R |
| PROF-10 | SHOULD | Special-category namespaces under a separate key | 4.6, 9.1.1 | extensions | R |

## MEM: Memory (SPEC §5)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| MEM-01 | MUST | Invalid paths rejected with `invalid_input`, never rewritten | 5.1 | all | S+ |
| MEM-02 | MUST | No two paths differing only in case | 5.1 | all | S+ |
| MEM-03 | MUST | `_index` is never required or generated | 5.1 | all | R |
| MEM-04 | MUST | Stored frontmatter validates against `memory.page.schema.json` (`title`, `updated` required) | 5.2 | all | S |
| MEM-05 | MUST | A frontmatter block at the start of `body` is parsed when `frontmatter` is absent; both together are rejected; frontmatter is never ignored | 5.2.2 | all | S+ |
| MEM-06 | MUST | An update without `sensitivity` or `partition` keeps the stored values | 5.2.2 | all | S+ |
| MEM-07 | MUST | Modifying a sensitive page or changing `sensitivity` needs `memory.sensitive:write` | 5.2.2 | all | S+ |
| MEM-08 | MUST | A write to a path holding a page the caller cannot read fails with `conflict` and reveals nothing else | 5.2.2 | all | S+ |
| MEM-09 | MUST | Server-stamped keys (`updated`, `recorded_at`, `id`, `source.principal`, `source.on_behalf_of`, `source.client`, `review`) ignore client values | 5.2.3 | all | S+ |
| MEM-10 | MUST | Server-stamped instants are RFC 3339 UTC with `Z` | 5.2.4 | all | S |
| MEM-11 | MUST | A page past `valid_until` is not presented as current without its dates, and its `lifecycle` is not rewritten | 5.2.4 | all | S+ |
| MEM-12 | MUST | Moving a page between partitions needs `write` on both | 5.3 | partitions | S+ |
| MEM-13 | MUST | A principal learns nothing about partitions it cannot read: names, contents, counts, errors, ranking | 5.3 | partitions | S+ |
| MEM-14 | MUST | `memory_write` that needs review stores a proposal and says so (`applied: false`), or fails with `forbidden`; never reports an unapplied write as applied | 5.4 | review | S+ |
| MEM-15 | MUST | Proposed and rejected pages are excluded from default retrieval and returned only to their author or reviewers who ask | 5.4 | review | S+ |
| MEM-16 | MUST | Review fields are kept even when review is resolved only on the management surface | 5.4 | review | A |
| MEM-17 | MUST | Retrieval filters partitions, sensitivity and review before ranking, counting or snippets | 5.5 | all | S+ |
| MEM-18 | MUST | Retrieval honors lifecycle and validity; `archived` excluded by default; pages past `expires` never returned | 5.5 | all | S+ |
| MEM-19 | MUST | `memory_search` accepts `as_of`, and reports `as_of_exact: false` when it cannot answer exactly | 5.5 | all | S |
| MEM-20 | MUST | No persistent derived structure readable outside `readable_by` | 5.5, 9.1 | all | R |
| MEM-21 | MUST | A page created under `style/` without `sensitivity` is stored as sensitive, with `sensitivity: sensitive` in its frontmatter | 5.7 | all | S+ |
| MEM-22 | MUST | Creating a new sensitive page needs only `memory:write` (or `memory:propose`) | 5.2.2 | all | S+ |
| MEM-23 | MUST | When a page moves to a partition that its `also_in` lists, that name leaves `also_in` and the other names stay | 5.3 | partitions, v0.4 | S+ |
| MEM-24 | MUST | A page the caller reads through a further partition is one result: retrieval finds and counts it once and never returns it twice | 5.5, 7.3 | partitions, v0.4 | S+ |
| MEM-25 | MUST | Every `memory_changes` result carries `changes`, `next_cursor` and `has_more` | 5.8, 6.2 | changes, v0.4 | S |
| MEM-26 | MUST | A call without a cursor starts from the start: it lists the pages the caller can read | 5.8 | changes, v0.4 | S+ |
| MEM-27 | MUST | A cursor carries no content | 5.8, 9.1.1 | changes, v0.4 | S+ |
| MEM-28 | MUST | Changes are listed in the order the server committed them, and following `next_cursor` skips none. A removal that has no commit (a narrowed grant or access list, a passed `expires`) is listed in the first sync after it applies (the first call, or those that follow it while `has_more` is `true`); its position relative to committed changes is not defined | 5.8 | changes, v0.4 | S+ |
| MEM-29 | MUST | A changed page is one object: the summary `memory_list` returns for it, with `changed_at` as a member of that same object, not nested, and without `reason` | 5.8 | changes, v0.4 | S+ |
| MEM-30 | MUST | The feed shows changes only to pages the caller can read with the token it holds now: partition access and sensitivity apply as in retrieval | 5.8, 5.5 | changes, v0.4 | S+ |
| MEM-31 | MUST | The feed lists `stale` and `archived` pages, with their `lifecycle` | 5.8 | changes, v0.4 | S+ |
| MEM-32 | MUST | The feed lists no proposed or rejected revision; a page appears when a change to it is approved | 5.8 | changes, review, v0.4 | S+ |
| MEM-33 | MUST | A page that was deleted, erased or is past `expires` is listed as a removal with reason `deleted`, `erased` or `expired` | 5.8, 8.10 | changes, v0.4 | S+ |
| MEM-34 | MUST | A page the caller could read and can no longer read (moved to another partition, made sensitive, access or grant narrowed) is listed as a removal with reason `deleted` | 5.8, 5.3 | changes, v0.4 | S+ |
| MEM-35 | MUST | A removal carries the page's `id`, the last `partition` the caller could read it in, `changed_at` and a `reason`, and no other member: never the path, the title or anything else of the page | 5.8 | changes, v0.4 | S+ |
| MEM-36 | MUST | No removal is listed for a page the caller could not read at some point after the position its cursor marks | 5.8 | changes, v0.4 | S+ |
| MEM-37 | MUST | A cursor older than the window for removals, one the server can no longer honor, or one the server did not issue or cannot read gets `cursor_expired` | 5.8, 6.3 | changes, v0.4 | S+ |
| MEM-38 | SHOULD | Removals are kept for a documented window, RECOMMENDED 30 days | 5.8 | changes, v0.4 | R |
| MEM-39 | MUST | The feed covers pages only: profile documents, extension data and audit entries are not in it | 5.8 | changes, v0.4 | S+ |
| MEM-40 | MUST | A `memory_changes` result holds at most `limit` changes; the server may return fewer or cap `limit`, and `has_more` tells the client to call again | 5.8, 6.2 | changes, v0.4 | S+ |
| MEM-41 | MUST | In a context that declares `changes`, every page has an `id`, and every page summary in the feed carries it | 5.8 | changes, v0.4 | S+ |

## TOOL: Tool surface and MCP mechanics (SPEC §6)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| TOOL-01 | MUST | Tool names match `^[a-z][a-z0-9_]{0,39}$`; dotted v0.2 names are never listed | 6.1 | all | S |
| TOOL-02 | MUST | Connection ids match `[a-z][a-z0-9]{0,15}` and are not reserved parts | 6.1 | connections | S |
| TOOL-03 | MUST | The tools required for the profile and features are listed: `memory_search`, `memory_read`, `memory_list`, `memory_write`, `context_brief`, `audit_list`; `profile_get` and `profile_update` with a profile; `memory_propose` and `review_list` with `review`; `partition_list` with `partitions` | 6.2 | all | S |
| TOOL-04 | MUST | Every listed tool has a `title`, annotations and an `outputSchema`; `openWorldHint` is false for standard tools | 6.2 | all | S |
| TOOL-05 | MUST | Standard tools' `inputSchema` is self-contained and has no top-level `oneOf`, `anyOf` or `allOf` | 6.2 | all | S |
| TOOL-06 | MUST | Successful results carry `structuredContent` that validates against the output schema | 6.2 | all | S |
| TOOL-07 | SHOULD | Results repeat structured content in a text block | 6.2 | all | S |
| TOOL-08 | MUST | Tool failures are `isError` results, not JSON-RPC errors; the first text block starts with `<code>: ` | 6.3 | all | S |
| TOOL-09 | SHOULD | Failures carry `structuredContent.error` with `code` and `message` | 6.3 | all | S |
| TOOL-10 | MUST | Reads of objects the caller cannot see produce `not_found`, never `forbidden` | 6.3 | all | S+ |
| TOOL-11 | MUST | `context_brief` never fails for a missing scope; it names what it left out | 6.2 | all | S+ |
| TOOL-12 | MUST | `memory_read` accepts exactly one of `path` or `id` | 6.2 | all | S |
| TOOL-13 | MUST | `memory_write` with a stale `expected_updated` fails with `conflict` | 6.2 | all | S+ |
| TOOL-14 | MUST | Connection tools are gated by `conn.<id>:*` and annotated `openWorldHint: true` | 6.4 | connections | S |
| TOOL-15 | MUST | Extension tools follow §6.1 to §6.3, are gated by `ext.<part>:*`, and their extension id is in discovery | 6.5 | extensions | S |
| TOOL-16 | SHOULD | PCP is declared as the MCP extension `io.github.pcp-protocol/pcp` with `pcp_version` and `discovery` | 6.6 | all | S |
| TOOL-17 | SHOULD | Server instructions name the context's kind (and controller for work and team) and never contain stored content | 6.6, 9.2.3 | all | S |
| TOOL-18 | MUST | `erase_request` defaults to a dry run, is annotated destructive, and offers only `subject` and `pages` | 8.9.4 | erase_request | S |
| TOOL-19 | MUST | `export_create` bundles only what the token can read and returns a status and download link | 8.1 | export_create | S+ |
| TOOL-20 | MUST | Only the controller, or a role it appointed for erasure, can use `erase_request` | 8.9.4 | erase_request | M |
| TOOL-21 | MUST | `memory_changes` is listed when the context declares the `changes` feature | 1.4, 6.2 | changes, v0.4 | S |
| TOOL-22 | SHOULD | A context that does not declare the `changes` feature does not list `memory_changes`, and answers a call to it as for an unknown tool | 5.8, 6.3 | all, v0.4 | S |

## SCOPE: Scopes, partitions and delegation (SPEC §7.1 to §7.4)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| SCOPE-01 | MUST | Only the implications of §7.1 hold: no `:write` implies `:read`; qualifiers need their base scope | 7.1 | all | S+ |
| SCOPE-02 | MUST | Sensitive pages are returned only with `memory.sensitive:read`, including in search, lists and `context_brief` | 5.2.1, 7.1 | all | S+ |
| SCOPE-03 | MUST | A fixed scope set, where used, is stated in the token's `scope` and on the consent screen | 7.1 | all | S |
| SCOPE-04 | MUST | Effective rights are the intersection of token scopes and the access list; access lists default to deny with `partitions` | 7.3 | partitions | S+ |
| SCOPE-05 | MUST | The access list is enforced in the data query itself | 7.3 | partitions | R |
| SCOPE-06 | MUST | Delegated reads use the intersection of the agent's and the human's access; delegation is decided from the token | 7.4 | delegation | S+ |
| SCOPE-07 | MUST | Delegated writes are stamped with `source.principal` and `source.on_behalf_of`, and their audit entries carry both | 7.4 | delegation | S+ |
| SCOPE-08 | MUST | A principal with `read` on a partition in a page's `also_in` can read the page as if it held `read` on the owner partition: `memory_read`, `memory_search` and `memory_list` return it | 7.3 | partitions, v0.4 | S+ |
| SCOPE-09 | MUST | `propose`, `write` and `review` on a page are decided by its owner partition alone: a right on a further partition never lets a principal change the page | 7.3 | partitions, v0.4 | S+ |
| SCOPE-10 | MUST | `also_in` gives read access to principals with `read` on a listed partition and to no one else: a principal with `read` on neither the owner partition nor a partition the page lists cannot read, find or list it | 7.3 | partitions, v0.4 | S+ |
| SCOPE-11 | MUST | Adding a partition to `also_in` needs `write` on the owner partition and on the partition added, and removing one needs `write` on the owner partition; without them the write fails with `forbidden` | 7.3 | partitions, v0.4 | S+ |
| SCOPE-12 | MUST | An `also_in` that names the owner partition, repeats a name, or names a partition that does not exist or that the caller cannot read is rejected with `invalid_input`, with the same message in every case, and is never dropped silently | 7.3 | partitions, v0.4 | S+ |
| SCOPE-13 | MUST | A non-empty `also_in` in a context without the `partitions` feature is rejected with `invalid_input`, never dropped silently; an empty array is accepted and has no effect | 7.3 | all, v0.4 | S+ |
| SCOPE-14 | MUST | An update without `also_in` keeps the stored list; an empty array clears it | 7.3 | partitions, v0.4 | S+ |
| SCOPE-15 | MUST | An update with `also_in` changes only the names the caller can read; stored names it cannot read are kept | 7.3 | partitions, v0.4 | S+ |
| SCOPE-16 | MUST | A page is returned with its `partition`, and with only those names in `also_in` that the caller can read | 7.3 | partitions, v0.4 | S+ |
| SCOPE-17 | MUST | A partition filter (`partitions` in `memory_search`, `partition` in `memory_list`) matches a page when the caller can read that partition and it is the page's owner partition or one of its further partitions; a caller who cannot read the owner partition never matches the page by filtering on the owner | 7.3 | partitions, v0.4 | S+ |
| SCOPE-18 | MUST | Changing `also_in` needs `write` on the owner partition: a proposal by a principal with only `propose` that carries a different `also_in` is refused with `forbidden`. The change goes through review only where a write by that principal to the owner partition itself needs review, and then takes effect when it is approved | 7.3 | partitions, review, v0.4 | S+ |
| SCOPE-19 | MUST | Deleting a partition removes its name from every `also_in` | 7.3 | partitions, v0.4 | M |
| SCOPE-20 | MUST | When a principal loses access to a further partition, the pages it read only through that partition leave its reach at once | 7.3 | partitions, v0.4 | M |
| SCOPE-21 | MUST | A page is never copied into a further partition's store to serve it; its indexes, embeddings and caches are content of the owner partition | 7.3, 5.5 | partitions, v0.4 | R |

## AUD: Grants and audit (SPEC §7.5)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| AUD-01 | MUST | Active grants can be listed (client, principal, scopes, created, last used, grant id) and revoked one by one | 7.5 | all | M |
| AUD-02 | MUST | An access log per context, exposed by `audit_list` under `audit:read` and to the controller | 7.5 | all | S |
| AUD-03 | MUST | Audit entries validate against `audit.entry.schema.json` | 7.5 | all | S |
| AUD-04 | MUST | Entries never contain page bodies, titles, paths, queries, profile values or unkeyed hashes of them | 7.5 | all | S+ |
| AUD-05 | MUST | An entry for every tool call (failed ones too), management action, review resolution, access-list change, grant change, principal change and key change | 7.5 | all | S+ |
| AUD-06 | MUST | `audit_list` to a non-controller removes categories, partitions and object ids the caller cannot read | 7.5 | all | S+ |
| AUD-07 | MUST | A change to a page's `also_in` is audited with the categories `memory` and `partition` | 7.3 | partitions, v0.4 | S+ |

## EXP: Export (SPEC §8.1 to §8.6)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| EXP-01 | MUST | The controller can make a full export at any time without the host's approval | 8.1 | all | M |
| EXP-02 | MUST | A partial archive declares omissions by category only and reveals nothing about unreadable data | 8.1 | all | A |
| EXP-03 | MUST | Kept archives are covered by the encryption declaration, expire, and are deleted by erasure | 8.1 | all | R |
| EXP-04 | MUST | Every export writes an audit entry | 8.1 | all | S+ |
| EXP-05 | MUST | Archive layout: zip or tar, root `manifest.json`, regular files only, paths per the grammar | 8.2 | all | A |
| EXP-06 | MUST | Pages are stored files (frontmatter valid, deterministic serialization) | 8.2 | all | A |
| EXP-07 | MUST | Defaults that change access are explicit in page files | 8.2 | all | A |
| EXP-08 | MUST | `context.json` validates and lists every principal and partition referenced | 8.2, 8.3 | all | A |
| EXP-09 | MUST | Never in an archive: credentials, keys, indexes, expired, deleted or erased data | 8.2 | all | A |
| EXP-10 | MUST | Manifest checks 1 to 8: schema, files both directions with SHA-256 and size, counts, paths, documents, references, omissions, constants | 8.3 | all | A |
| EXP-11 | MUST | Archive and file encryption declarations use `user` or `device` custody, never `host`, and never contain a key | 8.4 | all | A |
| EXP-12 | SHOULD | Under `user` or `device` custody the archive is encrypted to a controller key unless plaintext is requested | 8.4 | user, device | A |
| EXP-13 | MUST | Extension data under `extensions/<id>/`, listed in the manifest; connections carry configuration only | 8.5 | extensions, connections | A |
| EXP-14 | MUST | An exporter writes the version it implements; an importer checks both versions before writing | 8.6 | all | A |
| EXP-15 | MUST | A server that keeps earlier versions of pages exports them under `history/` and lists them | 8.2 | all | A |
| EXP-16 | MUST | An archive-level envelope uses a self-describing format, and the manifest inside repeats the declaration | 8.4 | all | A |
| EXP-17 | MUST | A page the requester reads through a further partition is in a partial archive as the requester sees it: with its `partition`, only the `also_in` names the requester can read, and its owner partition in `context.json` by name only, with an empty access list | 8.1 | partitions, v0.4 | M |

## IMP: Restore, import and round trip (SPEC §8.7, §8.8)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| IMP-01 | MUST | Unsafe archives (absolute or `..` paths, links, devices, duplicates) are rejected before writing | 8.7.1 | all | M |
| IMP-02 | MUST | Any failed manifest check rejects the archive with nothing written | 8.7.1 | all | M |
| IMP-03 | MUST | Restore only into an empty context, by its controller, from a full archive; all or nothing | 8.7.2 | all | M |
| IMP-04 | MUST | Restore keeps everything; principals stay unbound until bound; grants and connections are not restored | 8.7.2 | all | M |
| IMP-05 | MUST | Import marks pages (`source.origin: import`, `recorded_at`, `x_import`), applies review, keeps sensitivity, resolves conflicts, is idempotent, maps principals and partitions, converts timestamps, skips expired and erased pages | 8.7.3 | all | M |
| IMP-06 | MUST | Importers warn before importing into a context with a wider `readable_by` or another controller | 8.4, 9.2.3 | all | M |
| IMP-07 | MUST | Same-implementation round trip: files byte-identical after export, restore, export | 8.8 | all | A |
| IMP-08 | MUST | Cross-implementation round trip: bodies byte-identical, frontmatter equal as data | 8.8 | all | A |
| IMP-09 | MUST | Importers accept zip, tar and tar.gz | 8.2 | all | M |
| IMP-10 | MUST | Extension data the importer does not implement is never dropped silently | 8.5 | extensions | M |
| IMP-11 | MUST | Import maps the names in `also_in` with the `partition_map`; a name without a mapping, or on which the importer lacks `write`, is left out of `also_in`, kept in `x_import.also_in` and reported, and the page is still imported | 8.7.3 | partitions, v0.4 | M |

## ERA: Erasure and retention (SPEC §8.9, §8.10)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| ERA-01 | MUST | Erasure (`subject`, `pages`, `principal`, `context`) is available on the management surface | 8.9 | all | M |
| ERA-02 | MUST | Subject matching never widens a multi-word subject to single words | 8.9.1 | all | S+ |
| ERA-03 | MUST | The audit entry is written first; if it cannot be, nothing is deleted | 8.9.2 | all | R |
| ERA-04 | MUST | Receipts validate against `erasure.receipt.schema.json` and contain no subject, paths, titles, content or unkeyed hashes | 8.9.3 | all | A |
| ERA-05 | MUST | Receipts are kept for the life of the context and travel in exports | 8.9.3 | all | A |
| ERA-06 | MUST | With tombstones, import skips matching pages | 8.9.5 | all | M |
| ERA-07 | MUST | Pages past `expires`, and deleted pages, are never returned or exported | 8.10 | all | S+ |
| ERA-08 | SHOULD | Expired pages are deleted within the documented interval (RECOMMENDED 24 hours), audited as `retention.sweep` | 8.10 | all | R |

## KEY: Key custody (SPEC §9.1)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| KEY-01 | MUST | The declared custody matches behavior; the server documents which metadata it keeps readable | 9.1, 9.1.1 | all | R |
| KEY-02 | MUST | `host` custody lists `host` and never claims user-held keys, end-to-end encryption or unreadability | 9.1.2 | all | R |
| KEY-03 | MUST | U1: only wrapped context keys are stored, each opened by a principal's or grant's secret | 9.1.3 | user | R |
| KEY-04 | MUST | U2: decryption only during an authorized request; nothing kept afterwards, including key material at the token endpoint | 9.1.3 | user | R |
| KEY-05 | MUST | U3: no plaintext content at rest, in backups, replicas, queues, caches or archives | 9.1.3 | user | S+ |
| KEY-06 | MUST | U4: derived data encrypted, or blind-indexed under a key derived from the context key, and what blind indexes reveal is documented | 9.1.3 | user | R |
| KEY-07 | MUST | U5: every decrypting request is audited | 9.1.3 | user | S+ |
| KEY-08 | MUST | U6: revoking a grant deletes its wrapped key; removing a principal deletes theirs | 9.1.3 | user | M |
| KEY-09 | MUST | V1 to V4: keys and plaintext only on devices; relays pass TLS through with CAA-restricted certificates; host-side writers cannot read back; every path holds | 9.1.4 | device | R |
| KEY-10 | MUST | A token that can never unlock gets 401 `invalid_token`; a temporarily unavailable key gives `locked` without content | 9.1.5 | user, device | M |
| KEY-11 | MUST | Any recovery arrangement in which the host takes part is declared `host`; others are declared `escrow`, opt-in, shown with their holders, and can be ended | 9.1.6 | all | R |
| KEY-12 | MUST | Wrapping-key changes delete old wrapped copies; context-key rotation after removal (MUST for `device`, SHOULD for `user`) | 9.1.7 | user, device | R |
| KEY-13 | MUST | Under `user` and `device` custody the host cannot recover lost keys, and says so at setup | 9.1.7 | user, device | M |
| KEY-14 | MUST | Archives kept under `user` custody are encrypted to a controller key; the erasure digest key is content key material | 9.1.8 | user | R |
| KEY-15 | SHOULD | A server with `user` custody states what it does not protect against | 9.1.3 | user | R |
| KEY-16 | MUST | V5: a grant takes effect only once a principal approves it on one of their devices, and the device runtime verifies every token itself | 9.1.4 | device, v0.4 | R |
| KEY-17 | MUST | V5: a token the host can issue on its own unlocks nothing: the runtime rejects it with 401 `invalid_token`, however it was obtained (a new consent, a refresh, a step-up, managed authorization) | 9.1.4 | device, v0.4 | R |
| KEY-18 | MUST | V5: the runtime checks each token's scopes against the grant as the principal approved it, so the host cannot widen a grant | 9.1.4 | device, v0.4 | R |
| KEY-19 | MUST | `e2e: true` is declared only when V1 to V5 hold | 2.4, 9.1.4 | device, v0.4 | R |
| KEY-20 | MUST | Under `device` custody, every machine that holds keys or plaintext is a principal's device: the principal holds its administrative credentials, and the host can neither sign in to it nor change its software without the principal's consent | 9.1.4 | device, v0.4 | R |
| KEY-21 | MUST | A node the host operates, a machine the host rents to the principal and a node in an attested enclave are not counted as a principal's device; a server that serves a context through one declares `user` or `host` custody | 9.1.4 | device, v0.4 | R |
| KEY-22 | MUST | The server's documentation says how the device runtime is updated, and names the provider of a machine a principal rents | 9.1.4 | device, v0.4 | R |
| KEY-23 | MUST | A partition's own `encryption`, which `partition_list` returns, has the fields of §2.4 and meets its consistency rules | 2.4, 6.2, 9.1.9 | partitions, v0.4 | S |
| KEY-24 | MUST | The context's `encryption` states the widest case across its partitions: the widest `key_custody`, every party that any partition lists in `readable_by`, and `e2e` only if every partition declares it | 2.4, 9.1.9 | partitions, v0.4 | S |
| KEY-25 | MUST | A partition's declaration names no fewer parties than really can read its content and the data derived from it | 2.4, 9.1.9 | partitions, v0.4 | R |
| KEY-26 | MUST | The context's declaration is kept true whenever a partition is added or a partition's custody changes | 9.1.9 | partitions, v0.4 | R |
| KEY-27 | MUST | A sealed partition meets U1 to U6 (`user`) or V1 to V5 (`device`) for its own content, which is encrypted under partition keys of its own, never under a key that the wider custody lets the host use | 9.1.9 | partitions, v0.4 | R |
| KEY-28 | MUST | No index, embedding, cache, queue or worker of another partition holds a sealed partition's content; a search ranks it with other results only inside a request that decrypts it | 9.1.9 | partitions, v0.4 | R |
| KEY-29 | MUST | Removing a principal's `read` on a sealed partition, or the principal, deletes every copy of the partition key wrapped for them, and the partition key is rotated | 9.1.9, 9.1.7 | partitions, v0.4 | R |
| KEY-30 | MUST | A sealed partition's archives, exports and erasures follow §9.1.8 under its own custody, and its locked state follows §9.1.5 | 9.1.9 | partitions, v0.4 | R |
| KEY-31 | MUST | A sealed partition's page paths and titles are sealed with it; only the metadata of §9.1.1 stays readable under the context's custody | 9.1.9, 9.1.1 | partitions, v0.4 | R |
| KEY-32 | MUST | Moving a page into a sealed partition encrypts it under the partition's keys and deletes the readable copies the wider partition held, derived data included; a move in either direction is audited like any write | 9.1.9 | partitions, v0.4 | R |
| KEY-33 | MUST | A host component that cannot decrypt a partition treats its pages as locked and reveals no content | 9.1.9, 9.1.5 | partitions, v0.4 | R |

## CTX: Work, personal and organization control (SPEC §9.2)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| CTX-01 | MUST | A personal context has no `org` principal, and no organization holds a role, key, escrow share, or export or erasure right | 9.2.1 | all | A |
| CTX-02 | MUST | Under `user` custody, a person in an org-controlled context is told the organization can read it | 9.2.1 | org | M |
| CTX-03 | MUST | A context's kind never changes once it holds data; controller transfers need both sides and are audited | 9.2.1 | all | M |
| CTX-04 | MUST | A personal context's controller can always add a sign-in not delegated to an external identity provider | 9.2.2 | all | M |
| CTX-05 | MUST | Contexts of one person share no keys, grants, logs or partitions; derived wrapping keys use distinct inputs | 9.2.3 | all | R |
| CTX-06 | MUST | No context reveals another of the same person through tools, management views, audit entries, exports or errors | 9.2.3 | all | S+ |
| CTX-07 | MUST | Offboarding removes the principal at once: grants revoked, key copies deleted, delegation ended, status `removed`, id never reused | 9.2.4 | org | M |
| CTX-08 | MUST | Work and personal context are never mixed in one context | 1.2 | all | R |
| CTX-09 | SHOULD | A server bound to an identity provider removes or suspends principals the provider deprovisions | 9.2.4 | org | R |
| CTX-10 | SHOULD | The leaver export is offered as one step of offboarding | 9.2.4 | org | M |
| CTX-11 | MUST | Every partition key of a sealed partition is held under the context's controller: a copy is wrapped for a principal the controller appoints, who then has `read` on the partition, or for an escrow holder the controller names, whom the partition's `readable_by` lists as `escrow` | 9.2.5 | org, partitions, v0.4 | R |
| CTX-12 | MUST | The principal who seals a partition is told, when it is set up and on the management surface, who else can read it | 9.2.5 | org, partitions, v0.4 | M |
| CTX-13 | MUST | A personal context is never the only key holder for a partition of an organization-controlled context | 9.2.5 | org, partitions, v0.4 | R |
| CTX-14 | MUST | Removing a principal deletes every copy of a partition key wrapped for them and rotates every partition key they could unwrap | 9.2.5, 9.1.7 | org, partitions, v0.4 | R |
| CTX-15 | MUST | A partition is sealed only when the controller can reach its keys, and the last principal or escrow holder this relies on cannot be removed until another holds a copy | 9.2.5 | org, partitions, v0.4 | M |

## SEC: Security baseline (SPEC §9.3 to §9.8)

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| SEC-01 | MUST | OAuth endpoints and CIMD fetches are rate-limited; over the limit, 429 with `Retry-After` | 9.3 | all | S+ |
| SEC-02 | SHOULD | Limits keyed by client id or account, not IP alone; MCP limited per grant | 9.3 | all | R |
| SEC-03 | MUST | HTML surfaces send `frame-ancestors 'none'`, a restrictive CSP and `no-store` | 9.3 | all | S |
| SEC-04 | MUST | Data, keys and archives are never served from a web directory without an access check | 9.3, 9.4 | all | R |
| SEC-05 | MUST | Localhost: binds to loopback by default | 9.4 | local | S |
| SEC-06 | MUST | Localhost: `Host` other than `localhost`, `127.0.0.1` or `[::1]` is rejected | 9.4 | local | S |
| SEC-07 | MUST | Localhost: `Origin` checked against an allow list; POST needs `Content-Type: application/json` | 9.4 | local | S |
| SEC-08 | MUST | Localhost: every request is authenticated | 9.4 | local | S |
| SEC-09 | MUST | Every query, cache key, index and job carries the context id | 9.5 | multi | R |
| SEC-10 | MUST | Text blocks that carry content frame it with the preamble and escaped `<memory_data>` elements | 9.6 | all | S+ |
| SEC-11 | MUST | Proposals returned to reviewers carry `review="proposed"` or `"rejected"` | 9.6 | review | S+ |
| SEC-12 | MUST | Stored content never appears in instructions, tool descriptions or error messages | 9.6 | all | S+ |
| SEC-13 | MUST | Connection credentials stored encrypted, never logged, returned or exported | 9.7 | connections | R |
| SEC-14 | MUST | Overlay and private routes apply TLS and authorization; a network address never identifies a principal | 9.8 | routes | R |

## CONN: Connections (SPEC §2.3, §6.3, §6.4, §6.7, §7.1, §8.5, §9.1.1)

New in v0.4, from pull requests #71 to #77 and #94, collected by issue #41.
Checks that need a connected service skip unless the run has one: run them
with `--connection <id>` against a context that has a connection, with
`--connection-hook` against a server that offers the test hook, or check by
hand.

| Id | Level | Requirement | § | Profile | Check |
|---|---|---|---|---|---|
| CONN-01 | MUST | A `personal` context document carries neither `connections` nor `profile_extensions` | 2.3 | all, v0.4 | S |
| CONN-02 | SHOULD | A `work` context document carries neither | 2.3 | all, v0.4 | S |
| CONN-03 | MUST | `connection_types`, if present, is identical in the root document and every context document of the host, and does not change when a context adds or removes a connection | 2.3 | all, v0.4 | S+ |
| CONN-04 | SHOULD | `tools/list` lists a connection's tools even to a token without its scopes | 2.3, 3.5 | connections, v0.4 | S+ |
| CONN-05 | MUST | No `conn.<id>` scope is shown or granted unless connection `<id>` is present and enabled at consent | 7.1 | all, v0.4 | S+ |
| CONN-06 | SHOULD | Such a scope is dropped and the rest granted, with `scope` in the token response; `invalid_scope` only when nothing is left; the reason is not revealed | 7.1 | all, v0.4 | S |
| CONN-07 | MUST | A connection linked or enabled after consent is not reachable under an existing grant or after a refresh | 7.1 | connections, v0.4 | S+ |
| CONN-08 | MUST | Removing a connection removes its `conn.<id>` scopes from every grant | 7.1 | connections, v0.4 | S+ |
| CONN-09 | MUST | A connection's id does not change for its life | 6.4 | connections, v0.4 | S+ |
| CONN-10 | MUST | A new connection never gets an id that a grant of the context still names | 6.4 | connections, v0.4 | R |
| CONN-11 | MUST | Each connection tool's `title` names its connection's label, and the consent screen names each `conn.<id>` scope by type and label (a person checks the consent screen) | 6.4 | connections, v0.4 | S |
| CONN-12 | MUST | A restore recreates each archived connection under the same id, without credentials and unusable until authorized | 6.4, 8.7.2 | connections, v0.4 | M |
| CONN-13 | MUST | A connection that needs the person's action gets `action_required` with `structuredContent.error.connection` | 6.3 | connections, v0.4 | S+ |
| CONN-14 | MUST | Connection errors carry nothing the source returned | 6.3 | connections, v0.4 | R |
| CONN-15 | MUST | A source's tool titles, descriptions, parameter descriptions and server instructions are not passed on verbatim | 6.4 | connections, v0.4 | R |
| CONN-16 | SHOULD | Connection tools have host-written names, titles and descriptions | 6.4 | connections, v0.4 | R |
| CONN-17 | MUST | Connection tool annotations are the host's own, and results are framed with `kind="connection"` | 6.4, 9.6 | connections, v0.4 | S+ |
| CONN-18 | SHOULD | A source's destructive tools are off until the person turns them on for that client | 6.4 | connections, v0.4 | M |
| CONN-19 | MUST | Data kept from connections is covered by the context's `encryption` declaration | 9.1.1 | connections, v0.4 | R |
| CONN-20 | MUST | Erasure collects and deletes data kept from connections | 8.9.2, 9.1.1 | connections, v0.4 | R |
| CONN-21 | MUST | `connection_data: "live"` only when nothing fetched is kept after its request | 2.3, 9.1.1 | connections, v0.4 | R |
| CONN-22 | SHOULD | The management surface says that erasure does not reach the source | 9.1.1 | connections, v0.4 | M |
| CONN-23 | MUST | Each `connections/<id>.json` validates against `connection.schema.json` | 8.5 | connections, v0.4 | A |
| CONN-24 | MUST | `settings` holds nothing that grants access to the source (the archive checker checks names only; the rest needs review) | 8.5 | connections, v0.4 | A |
| CONN-25 | MUST | An importer never treats a restored or imported connection as authorized, and ignores unknown settings | 8.5 | connections, v0.4 | M |
| CONN-26 | MUST | Each connection declares `live` or `kept`, shown only to callers authorized for it; `connection_data` states the widest case | 6.7, 2.3 | connections, v0.4 | S |
| CONN-27 | MUST | Kept data that a tool other than the connection's own can return is a page or extension record marked with the connection (`source.connection`) | 6.7 | connections, v0.4 | R |
| CONN-28 | MUST | Kept pages enter as reference pages (approved, `stale`), never as proposals; a sync changes only pages whose latest change is its own | 6.7 | connections, v0.4 | S+ |
| CONN-29 | MUST | One audit entry per sync run under `service:sync`, with counts | 6.7 | connections, v0.4 | R |
| CONN-30 | MUST | Only the controller switches a connection from `live` to `kept`, explicitly, and the switch is audited | 6.7 | connections, v0.4 | M |
| CONN-31 | MUST | Removing a connection with kept data offers deletion, by default, and says what happens | 6.7 | connections, v0.4 | M |
| CONN-32 | MUST | A restore recreates every connection as `live` | 6.7 | connections, v0.4 | M |
| CONN-33 | MUST | Pages kept from a connection appear in `memory_changes` like any other page; a kept page that a sync run deletes, or that is deleted with its connection, is listed as a removal like any other deleted page | 6.7 | connections, changes, v0.4 | S+ |
