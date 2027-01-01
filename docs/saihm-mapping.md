# PCP and SAIHM: a mapping

*Informative. A first draft, written for discussion in the W3C AI Agent
Memory Interoperability Community Group. It compares PCP v0.4 (release
candidate, [`SPEC.md`](../SPEC.md)) with
[`draft-saihm-memory-protocol-03`](https://datatracker.ietf.org/doc/draft-saihm-memory-protocol/)
of 11 October 2026, the custodial profile. "SAIHM §n" is a section of that
draft; "§n" alone is a section of the PCP specification, and "part n" is a part
of this page.*

*Status: nobody has implemented this mapping. The SAIHM author commented
on parts 5.3, 5.4 and 5.7 and on questions 5 and 6 on 28 December 2026,
which is not a review of the whole page. Where the two documents do not
fit, this page says so instead of bending either one. Corrections are
welcome in [issues](https://github.com/pcp-protocol/pcp/issues).*

## 1. In short

The two specifications answer different questions, and overlap in the
middle.

| | SAIHM | PCP |
|---|---|---|
| The unit | A **cell**: one encrypted, signed, content-addressed blob. Its content is an opaque string | A **page**: Markdown with frontmatter, at a path, in a partition |
| Strongest at | Proof: every write, share and erasure leaves a signed receipt in a public log that a third party can check | Meaning and movement: who wrote and who approved each page, who may read it, and an archive that carries all of it to another server |
| Who is identified | A **holder**, by the hash of a public key | A **principal** (`human:`, `agent:`, `org:`, `service:`) inside a **context** with one controller |
| Access | Sharing contracts: these cells, to these holders, read only, revocable | OAuth scopes as the upper bound, a per-partition access list, sensitivity, review |
| Leaving | Not covered: no export or import | Export, restore and import with a checked manifest (§8) |
| Reached through | Eight MCP tools in a client that forwards to an operator over HTTPS | MCP tools served by the context's own server |

So the short version of the mapping is: **a cell can carry a page, and a
page can point at its cell.** SAIHM then supplies what PCP does not have
(signatures and a public record), and PCP supplies what SAIHM leaves open
(what the content means, who approved it, and how it moves).

## 2. Concepts

| SAIHM | PCP | Fit |
|---|---|---|
| Operator (SAIHM §1.4) | Host | Same role. The PCP controller (§1.2) has no SAIHM counterpart: in SAIHM each holder decides about its own cells |
| Holder, `holderId` | Principal (§1.3) | One `holderId` per principal per context, kept in a table by the server. SAIHM §9.1 already suggests separate holder ids per context |
| Memory: all cells of one holder | A context, or the pages one principal wrote in it | Partial. A PCP team context holds pages by many principals under one controller |
| Cell | One revision of one page | See part 4.2. Cells never change; pages do |
| `cellId` | No direct counterpart | A page has a path and an optional `id`, both stable across edits. A `cellId` names one write |
| `timestamp` (UNIX seconds) | `recorded_at`, `updated`, `source.at` (RFC 3339 UTC) | Direct, converting the format. PCP keeps sub-second precision; SAIHM does not |
| `tier` | None | Carried as an import field (part 4.1) |
| Cell signature (SAIHM §2.3) | None | PCP's `source.principal` is stamped by the server and is not signed. Signed manifests are an open item for v0.5 (§11) |
| Custodial profile, `custody: "custodial"` | `encryption.key_custody: host`, `readable_by: [principals, host]` (§2.4) | Direct |
| Holder-held keys (out of scope in SAIHM §1.2) | `user` and `device` custody (§9.1) | PCP specifies these; SAIHM defers them |
| Receipt in a public audit log (SAIHM §2.5) | Audit entry in the context's access log (§7.5) | Partial: same events, opposite audience. See part 5.7 |
| Sharing contract (SAIHM §2.6) | Partition access list, `also_in` (§5.3, §7.3) | Partial. See part 5.5 |
| Erasure of one cell, two classes (SAIHM §2.7) | Erasure by page, subject, principal or context, with a receipt (§8.9) | Partial. See part 5.4 |
| Governance proposals and votes (SAIHM §4.8 to §4.10) | None | Out of PCP's scope |
| None | Profile (§4), review (§5.4), sensitivity, validity and retention dates, relations between pages, connections (§6.4), export and import (§8) | Out of SAIHM's scope |

## 3. Tools

| SAIHM tool | Nearest PCP tool | Notes |
|---|---|---|
| `saihm_remember(content)` | `memory_write(path, body, frontmatter)` | SAIHM takes one string and returns a `cellId`. PCP needs a path and a title |
| `saihm_recall(query?)` | `memory_search(query)`; with no query, `memory_list` then `memory_read` | SAIHM returns every match in one array. PCP pages its results (`limit`, `cursor`) and can answer `too_large` |
| `saihm_forget(id)` | `erase_request` with `ids` or `paths` | PCP's tool is optional, defaults to a dry run, and is limited to the controller or a role it appoints (§8.9.4). A SAIHM holder erases its own cells |
| `saihm_status()` | Discovery (§2.3), `partition_list`, `audit_list` | See part 5.6 |
| `saihm_share`, `saihm_revoke_share` | None | In PCP the access list is changed on the management surface, not through an MCP tool (§7.3) |
| `saihm_governance_propose`, `saihm_governance_vote` | None | |
| Session prompt (SAIHM §4.11) | `context_brief` | Both exist to load context at the start of a conversation |
| None | `profile_get`, `profile_update`, `memory_propose`, `review_list`, `review_resolve`, `memory_changes`, `export_create` | |

Both documents treat what the tools return as untrusted. SAIHM puts the
duty on the client: mark cells written by another holder and keep a line
break in recalled text from starting a new report line (SAIHM §7 items 7 to
9). PCP puts it on the server: frame every stored item in a `<memory_data>`
element that carries its provenance (§9.6). The two do not conflict.

## 4. Fields

### 4.1 Reading SAIHM memory into a PCP context

SAIHM has no export format, so an importer reads through `saihm_recall`
with no query, as the holder, and runs in import mode (§8.7.3) under the
shared rules of [`interop.md`](interop.md) §1.

| SAIHM (`saihm_recall` element) | PCP |
|---|---|
| `cellId` | path `saihm/<cellId>`; `x_import.id` |
| `plaintext` | body, byte for byte. `title` derived from the first line ([`interop.md`](interop.md) §1) |
| `plaintext` that is itself a page file (part 4.2) | The frontmatter block is parsed as the page's frontmatter, as on any import. The path comes from `x_saihm.path` when present |
| `holderIdHex` equal to the caller's | `source.principal` through the `principal_map`, else the importing principal |
| `holderIdHex` of another holder (a shared cell) | Not imported by default, and counted in the import report. It is another holder's memory, shared read only and revocable; a copy would outlive the revocation. An importer MAY import it when the person asks, with `source.principal` mapped and the original `holderIdHex` in fields |
| `timestamp` | `source.at` and `updated`, as RFC 3339 UTC |
| `tier`, `kekVersion`, `cellNonce`, `holderSignaturePrefix` | fields |
| Erased cells | Never returned by the operator, so never imported |
| `x_import.format` | `saihm` |

An importer SHOULD also record the operator's endpoint origin (never its
credential) and the holder's `holderId` in fields. With them, a reader of
the imported page can still find the cell's `REMEMBER` receipt in the
operator's public log and check when the cell was written and by which
holder key. This is the one piece of the cell's proof that survives the
move, because the signature itself covers the ciphertext, which does not
travel.

### 4.2 Carrying a PCP page in a cell

A cell's content is one string. To store a page in a cell without loss, the
content is **the page as an export writes it** (§8.2): the YAML frontmatter
block, then the body. A SAIHM client that knows nothing of PCP still gets
readable Markdown.

| PCP | SAIHM |
|---|---|
| The page file (frontmatter and body) | `content` of `saihm_remember` |
| Path | No cell field. It is in the server's own table from path to current `cellId`, and MAY be repeated inside the content as `x_saihm.path` so that the content stands alone |
| An edit to the page | A new cell. The server points the path at the new `cellId`. The old cell stays as history, or is erased when the page keeps no history |
| `source.principal` | The holder whose key signs the cell |
| `recorded_at`, `updated` | The cell `timestamp` of the first and of the latest cell |
| `partition`, `also_in`, `sensitivity`, `review` | Inside the content only. SAIHM does not interpret them, so the server enforces them before it answers `saihm_recall` (part 5.3) |
| Pending proposals (§5.4) | Cells that only their author and the reviewers are served |

The other direction is the bridge for provenance. A server that keeps
pages in cells SHOULD put this on each page:

```yaml
x_saihm:
  cell_id: 3f9a...      # the cell that holds this revision
  receipt_id: 71c2...   # its REMEMBER receipt in the public log
  holder_id: ab4f...    # the holder whose key signed it
  log: https://operator.example/log
```

`x_*` keys survive export and restore unchanged (§8.8), so a PCP archive
then carries, for every page, a pointer to a signed public record of who
wrote it and when. That is a checkable form of what `source.principal`
and `recorded_at` only assert.

## 5. One server that supports both

The simplest arrangement keeps both specifications intact: the PCP server
also acts as a **SAIHM operator**. It answers the HTTPS binding (SAIHM §3)
next to its MCP endpoint, and agents that speak SAIHM use the unmodified
SAIHM client, which stays at exactly eight tools (SAIHM §7 item 1). Both
surfaces read and write the same pages. Each subsection says what such a
server does, and where a rule of one document limits the other.

### 5.1 Identity and credentials

1. The server keeps one holder key pair for each principal of each context
   (SAIHM §2.2) and writes its `KEY` receipt before the principal's first
   cell. Principal ids, which can be handles, never enter the public log.
2. The `Authorization` value the SAIHM client sends is a PCP access token.
   The server derives the principal from it and the holder from the
   principal, never from tool input (§1.3 rule 2).
3. The token's scopes stay the upper bound (§7.3): `saihm_remember` needs
   `memory:write` or `memory:propose`, `saihm_recall` needs `memory:read`,
   `saihm_forget` needs `erase:write`.

### 5.2 Writing

`saihm_remember` creates a page. The server assigns the path
`saihm/<cellId>`, unless the content is a page file that names one
(`x_saihm.path`), and derives a title when there is none. In a context with
review, a principal that only has `propose` gets a proposal: the cell and
its receipt exist, but the page is served to others only once approved
(§5.4). The approval is a PCP event with no SAIHM receipt type. This is the
largest gap on the SAIHM side for team use: its log can show who wrote a
cell, not who approved it.

### 5.3 Recall

`saihm_recall` returns a cell only if the same principal could read the
page through `memory_search` with the same token: partition access,
`also_in`, sensitivity (`memory.sensitive:read`), `expires` and review
state all apply (§5.5). The checks of SAIHM §4.3 (recompute the `cellId`,
verify the signature, consult the erasure list) come on top. A caller never
learns from this tool that a cell it may not read exists (§5.3 item 5).

This is stricter than SAIHM, and the two rules conflict. Under SAIHM §4.3
a recall with no query returns all of the caller's own cells, and the
covered cells of every active contract that names the caller. It leaves
out only cells that were erased or that fail verification. So:

- **Another holder's page** reaches the caller only if an active contract
  covers its cell, as well as the partition (part 5.5). Partition access
  alone is not enough.
- **The caller's own page** that PCP withholds, because it has expired,
  was rejected, or is sensitive and the token lacks
  `memory.sensitive:read`, is a cell SAIHM says to return. The PCP rule
  wins on a PCP server, so that recall does not conform to SAIHM §4.3. A
  server can keep these cases rare: erase a page's cell when the page
  expires, and give the SAIHM client a token that can read all of the
  principal's own pages.

### 5.4 Erasure

1. `saihm_forget` on a cell is a PCP erasure of kind `pages` (§8.9) for the
   page revision in that cell. The PCP rule on who may erase still holds:
   the controller, or a role it appoints. In a personal context that is the
   holder. SAIHM asks only who holds the cell, not who created the page or
   who controls the context (SAIHM §4.4). Each author holds the cells they
   write (part 5.1), so in a team context the server has to appoint every
   author to erase the cells they hold, and no others. Answering
   `not_holder` to an author about their own cell does not conform to
   SAIHM: that error is for a caller who does not hold the cell.
2. Order. PCP writes its own audit entry first and aborts if it cannot
   (§8.9.2 item 2). Then access is withdrawn, then the SAIHM `FORGET`
   receipt is written (SAIHM §2.8), then the PCP receipt. The two orders
   do not conflict.
3. Reach. PCP erasure also removes what was derived from the page (index
   entries, embeddings, consolidation output) and checks for residue.
   SAIHM does not ask for this; a server that supports both does it.
4. Class. PCP requires the server to delete the targets from every copy
   it controls, so SAIHM's access-control class (keep the ciphertext and the
   keys, stop serving) is not enough for a PCP server. Destroying every
   wrapped copy of the cell's key is SAIHM's cryptographic class, and a PCP
   receipt records it per store as `shredded` (§8.9.3).
5. Public traces. The `FORGET` receipt and the erasure list name the
   `cellId` in public. A `cellId` is a hash over ciphertext made with a
   random key and nonce, so it does not let anyone test a guess at the
   content, which is what the PCP receipt rule guards against (§8.9.3).
   It does show that this holder erased something, and when.
6. SAIHM has no erasure by subject, by former principal or of a whole
   context. Those stay on the PCP side. Each cell they remove still gets a
   `FORGET` receipt.

### 5.5 Sharing

A sharing contract and a partition do the same job from opposite ends: a
contract lists cells and gives them to named holders; a partition is a
named group of readers, and pages are placed in front of it.

A contract can be carried by PCP as follows: a partition named
`c-<first 62 characters of the contractId>` whose readers are the
grantees; each covered page lists it in `also_in` (§7.3); revoking the
contract deletes the partition, which removes the name from every page
(§7.3 item 7). Read-only fits exactly, since `also_in` gives read and
nothing else.

Three parts of a contract have no PCP rule and would be server behavior:

- **Expiry.** A `TEMPORARY` contract ends within 24 hours. A PCP access
  list entry has no end time.
- **Acceptance.** A grantee accepts or declines a contract (SAIHM §2.6).
  PCP has no step in which a reader accepts a page placed in front of it.
- **Who decides.** In SAIHM the holder shares its own cells. In PCP the
  controller runs the access list, and adding to `also_in` needs `write`
  on both partitions.

One part has no PCP counterpart at all: a contract can name a holder
outside the sharer's own memory, such as another person. PCP v0.4 shares
only among the principals of one context. Sharing between two contexts is
an open question for a later version (§11, federation), and SAIHM's
contract is a worked design for it.

### 5.6 Status

| `saihm_status` field | Source in PCP |
|---|---|
| `agentIdHashHex` | The caller's holder id (part 5.1) |
| `custody` | `custodial` when `encryption.key_custody` is `host`. Under `user` or `device` custody the custodial profile does not apply |
| `shards` | Page counts, limited to what the caller can read |
| `contracts` | The contract partitions of part 5.5 that the caller created |
| `bfsi_R` | The number of public receipts for the holder in the window. A client can compare it with its own entries from `audit_list`, which is the check the index is meant to allow |
| `prs`, `governance` | No PCP source |

### 5.7 The two logs

Both documents log every state change and keep content out of the log.
They differ on who may read it. A PCP access log is private to the
context: the controller sees all of it and other principals see their own
entries, with anything they cannot read removed (§7.5). A SAIHM audit log
is public, and lists receipts by holder (SAIHM §2.5).

A server that supports both keeps both. They do not replace each other:
the PCP log also records reads, grants, access-list changes and failed
calls, and the SAIHM log is the only one a third party can verify.

The cost is real and should be stated to the controller before it is
switched on: the public log shows how many cells each holder wrote and
erased, and when (SAIHM §9.3). PCP goes to some length to keep counts from
leaking across partitions (§5.3 item 5). Per-context holder ids (part 5.1)
keep the log from linking a person across contexts, but inside a team
context the activity of each principal is visible to anyone who knows its
holder id. SAIHM §9.1 mentions a log whose entries the operator can
restrict, but a conforming log in revision 03 is public: SAIHM §2.5 says
it MUST let any party fetch and list entries. A team context that cannot
accept that should not switch the SAIHM side on.

### 5.8 Errors

| SAIHM error | PCP |
|---|---|
| `unauthenticated` | HTTP 401 (§3) |
| `empty_content`, `invalid_grantee`, `invalid_mode`, `invalid_scope`, `invalid_expiry`, `unknown_scope` | `invalid_input` |
| `not_holder` | `forbidden` when the caller may know the object exists, else `not_found` (§6.3) |
| `shard_not_found`, `contract_not_found`, `proposal_not_found` | `not_found` |
| `rate_limited` | `rate_limited` |
| `operator_storage_unavailable`, `operator_log_unavailable` | `internal`. PCP has no code that says "the effect happened and its record is pending" (SAIHM §2.8) |
| `governance_disabled` | `unsupported` |
| None | `locked` (§9.1.5): the context's keys are not available right now. It cannot occur in the custodial profile |

## 6. What does not map

From SAIHM, with no place in PCP today:

- Signatures on each item and a log a third party can verify.
- A stated erasure class per operator. PCP records how each store was
  cleared in every receipt, but a server does not declare a class up front.
- Sharing with expiry, with acceptance, and across the memories of two
  parties.
- Governance.

From PCP, with no place in SAIHM today:

- Any structure inside the content: title, type, dates, sensitivity,
  relations between items.
- Approval: who reviewed an item and when.
- Partitions and a controller, so a team memory is more than a set of
  individual memories with contracts between them.
- Scoped credentials. SAIHM leaves authentication to the operator.
- Export and import. In the custodial profile the operator creates the
  holder's key, so a holder that moves to another operator gets a new
  identity and new `cellId`s, and nothing in the draft carries the old
  receipts along. A PCP archive with the `x_saihm` pointers of part 4.2 is one
  way to do it.
- Holder-held keys, which SAIHM defers and PCP specifies as `user` and
  `device` custody.

## 7. Questions for the group

1. **A content profile.** Should the group define an optional, typed
   content for a cell, so that two operators agree on more than "a string"?
   A PCP page file (part 4.2) is one candidate; any Markdown with frontmatter
   would do.
2. **Approval as a receipt.** Would a receipt type for "this holder
   approved that cell" belong in SAIHM? It would let the public log carry
   review, which team use needs.
3. **Moving between operators.** What does a holder take along: the
   plaintext, the receipts, the identity? Parts 4.1 and 4.2 give a first
   answer for the plaintext and the receipts. The identity is open.
4. **Token audience.** A PCP token is bound to one context's MCP endpoint
   (§3.4 item 2). Whether the operator endpoint of part 5 is the same resource,
   and how a SAIHM client that is configured with one fixed header value
   obtains and refreshes such a token, is not settled here.
5. **Public log and team contexts.** Answered by the draft's author on
   [28 December 2026](https://lists.w3.org/Archives/Public/public-ai-agent-memory-interop/2026Dec/0063.html):
   in revision 03 a conforming log is a public one (SAIHM §2.5), so a
   restricted log is not.
6. **The eight-tool rule.** Answered in the same message: a PCP server
   that lists the eight `saihm_*` tools next to its own does not meet
   SAIHM §7 item 1. The arrangement at the start of part 5 does.
7. **Test vectors.** Which of the above should become shared test vectors
   first? The import table of part 4.1 and the erasure order of part 5.4 are the
   two that can be tested without changing either specification.

## 8. References

- The Sovereign AI Horizontal Memory (SAIHM) Protocol,
  `draft-saihm-memory-protocol-03`, 11 October 2026, work in progress:
  <https://datatracker.ietf.org/doc/draft-saihm-memory-protocol/>
- W3C AI Agent Memory Interoperability Community Group:
  <https://www.w3.org/community/ai-agent-memory-interop/>
- PCP specification: [`SPEC.md`](../SPEC.md). Importer mappings for other
  memory tools: [`interop.md`](interop.md).
