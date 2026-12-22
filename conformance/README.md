# PCP conformance suite

Black-box checks of a PCP server against
[`docs/conformance.md`](../docs/conformance.md), which lists every
requirement of SPEC v0.4 with a stable id: 292 of them, 95 new in v0.4 and
tagged `v0.4`. This is suite 0.4, for the v0.4 release candidate. It still
checks a v0.3 server. Each result names the id it
checks, so a report reads as "AUTH-25 pass, SEC-10 fail" against the
document.

The suite checks what can be checked from outside: discovery, OAuth,
the MCP transport, the tool surface, scopes and leak tests with canary
strings, framing, audit entries, and export archives. Requirements that
need the management surface (`M`) or review evidence (`R`) are listed in
the report as manual; a conformance claim covers them by a person's check.

## Install

One command, from anywhere, with Python 3.10 or later:

```bash
pipx install "git+https://github.com/pcp-protocol/pcp"
```

or, in a virtual environment you already have, `pip install "git+https://github.com/pcp-protocol/pcp"`. Add `@<tag>` to pin the suite version a claim names. This installs the `pcp-conformance` command with the requirement list and the schemas it checks against bundled in, so it needs no checkout. To check JWE-encrypted export archives, add the `cryptography` package (an optional extra: `pip install "pcp-conformance[jwe] @ git+https://github.com/pcp-protocol/pcp"`).

Working from a clone instead, as before:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r conformance/requirements.txt
```

The suite uses the standard library for HTTP and `jsonschema` and `pyyaml`
for the schemas in [`schemas/0.4/`](../schemas/0.4/) (and
[`schemas/0.3/`](../schemas/0.3/) in a run for v0.3).

## Run it

Against a server, writing a report a claim can link to:

```bash
pcp-conformance run --endpoint https://ctx.example.com/mcp --profile personal --report-dir report
```

From a clone, in the `conformance/` directory, the same suite runs as
`python3 -m pcp_conformance run ...` with the same options.

By default the suite is **read-only**: it fetches discovery and metadata,
sends unauthenticated and invalid requests, and registers nothing. Checks
that need more say so and are skipped. Widen it with:

| Option | What it allows |
|---|---|
| `--interactive` | Run OAuth in your browser: the suite prints an authorization URL and catches the redirect on a loopback port. Each scope set the checks need is one approval. |
| `--token T [--token-scopes "a b"]` | Use an access token you already have, instead of OAuth. Checks that need other scopes are skipped. |
| `--allow-register` | Register OAuth clients and check the DCR rules, and probe the CIMD fetcher with addresses it must refuse (it should never fetch them). `--interactive` and `--allow-writes` also register the one client they need, but only this flag runs the registration and CIMD checks. |
| `--allow-writes` | Write test pages. Every page lives under `pcp-conformance/<run id>/` (one under `style/`, for the §5.7 default) and carries a unique canary string. **Use a throwaway context** and delete the context afterwards: no required PCP tool deletes pages. If the server offers `erase_request`, that removes them too. |
| `--allow-load` | Send a burst of bad token requests to check rate limiting (SEC-01). Only against a test deployment. |
| `--other-endpoint URL` | A second context of the same person, for audience binding (AUTH-25) and separation (CTX-06). With `--allow-writes` the suite writes one canary page into it too, so it must also be a throwaway context. |
| `--second-token T` or `--second-login NAME`, `--private-partition P` | A second principal and a partition it cannot read, for the team checks. The checks of further partitions (`also_in`) use them too, and find the other partitions they need in the two principals' `partition_list` answers: one the first principal can write and the second can read, and, for some checks, one more that the second cannot read. A check that lacks a partition says so and is skipped. |
| `--delegated-token T` | An agent token acting for a human, for the delegation checks. |
| `--scan-path DIR` | The server's data directory. Under `user` custody the suite writes a canary and searches every file for it (KEY-05). |
| `--revocation-wait S` | How long to wait for a revoked grant to stop working (default 300, the SPEC's bound). |
| `--pcp-version V` | The PCP version to check: `0.3` or `0.4`. By default, the version the context document announces, else `0.4`. A run checks documents against the schema set of that version (`schemas/<version>/`). Requirements tagged `v0.4` in `docs/conformance.md` are left out of a run for `0.3`. A server emits one version (SPEC §2.6), so a run for a version the server does not announce fails DISC-03. |
| `--connection ID` | A connection present and enabled in the context, for the CONN checks that need one. Without it they look for connection tools in `tools/list` and skip if there are none. |
| `--connection-hook URL` | A test hook that adds, removes and changes connections during the run, so the CONN checks that need a connection to come and go can run (CONN-07, 08, 09, 13, 17, 28). The reference server offers one in `--test-mode`; see [Connection hook](#connection-hook). |
| `--changes-hook URL` | A test hook that deletes a page and expires change-feed cursors, for the two change-feed cases that no PCP tool can set up (the `deleted` reason in MEM-33, and a cursor past the window in MEM-37). Without it MEM-37 still runs, with a cursor the server never issued. The other change-feed checks need only `--allow-writes`. The reference server offers the hook in `--test-mode`; see [Changes hook](#changes-hook). |
| `--only IDS` | Run only the checks that cite these ids. A check that cites several ids runs whole, so the report can list ids you did not name. |
| `--profile personal\|team` | The profile the run is for, written into the report. Requirements that belong only to the other profile are marked not applicable. Without it the report uses the server's own claim when it names exactly one profile, else `unspecified`, and says that a claim needs a profile (SPEC §10.3). |
| `--json` | Print the report to standard output as JSON instead of the readable list. |
| `--report FILE`, `--report-md FILE`, `--report-dir DIR` | Write the JSON report, the Markdown report, or both (`DIR/pcp-report.json` and `DIR/pcp-report.md`). The report is written even when a check fails. |

Give the server a port nothing else on the machine uses: the loopback check (SEC-05) connects to the machine's other addresses on that port, and cannot tell your server from another program that answers there.

The exit status is 1 if any MUST failed. A failed SHOULD is a warning. A
skipped check is not a pass: SPEC §10.3 says how skipped requirements count
toward a claim.

### Archives

```bash
python3 -m pcp_conformance archive context.pcp.zip            # SPEC §8.3 checks
python3 -m pcp_conformance roundtrip a.pcp.zip b.pcp.zip       # SPEC §8.8, same implementation
python3 -m pcp_conformance roundtrip a.pcp.zip b.pcp.zip --cross   # across implementations
```

`archive` unpacks safely (it refuses absolute paths, `..`, links and
repeated names, as an importer must) and runs the same checks as
[`scripts/validate_schemas.py`](../scripts/validate_schemas.py). Pass
`--keys` with a JSON key file to check file-level JWE content.

## The report

The JSON report records the suite name and version, the PCP version (`spec_version`), the profile, the date and time of the run, the endpoint, the options used (tokens are never written), and one entry per requirement id in `docs/conformance.md` under `requirements`. Each entry has the id, level, section, the profile column, how it is checked, and its `status`:

| Status | Meaning |
|---|---|
| `pass` | Checked and met. |
| `fail` | A MUST was not met. The exit status is 1. |
| `warn` | A SHOULD was not met. |
| `skip` | The check did not run. `skip_kind` says why: `not_applicable` when the context does not use the feature (for example partitions or review), `not_run` when the run lacked an option, a token or an approval. A `not_run` skip is not a pass: SPEC §10.3 says it still has to pass in another run or be checked by a person. The readable output shows the first kind as `N/A` and the second as `SKIP`. |
| `manual` | Not checkable from outside (`M`, `R`, and `A` requirements); a person checks it. |

An id that more than one check covers has one entry, with the first of these that any check gave: `fail`, `warn`, `pass`, `skip` (SPEC §10.3). `requirement_summary` counts the entries by status, and `skipped` counts the skips of each kind. `notices` lists what a reader must know that no single requirement says: for example that discovery `export` is not `true`, so no claim is possible from the run (SPEC §10.3 item 4). The older `findings` list, one row per check result, is still written. The Markdown report holds the same header, the counts, every failure, warning and skip with its message, and the ids that passed, so it can be linked from a claim or attached to a build. A claim links the report and names the same suite version, PCP version and profile.

## The reference server

[`reference/server.py`](reference/server.py) is a small PCP v0.4 server, in
memory and in one file, that exists so the suite can run in CI. It is not for
real data. It emits `"pcp_version": "0.4"` and its documents validate against
[`schemas/0.4/`](../schemas/0.4/). It has no v0.3 mode: a server emits one
version (SPEC §2.6), and the v0.3 reference server is the one in the `v0.3`
tag. It serves three contexts on `127.0.0.1`: a personal one, a work one
controlled by an organization, and a team one with partitions and review.
In `--test-mode` it approves authorizations at once for the user named by
`login_hint`.

The team context has four partitions, so the checks of further partitions
(`also_in`, SPEC §7.3) have what they need: `default`, `private`, `shared`
and `vault`. `dana` has every right on all four. `scout` reads and proposes
on `default`, also writes on `shared`, and has nothing on `private` and
`vault`. `vault` carries its own `encryption` declaration, the same as the
context's, for the checks of SPEC §9.1.9.

The personal and team contexts declare the `changes` feature and offer
`memory_changes` (SPEC §5.8). The work context does not, so one run checks a
context without the feed: it must not list `memory_changes` (TOOL-22). Every
document of the host carries `connection_types` with the one type of test
connection it offers, `notes`.

```bash
conformance/run-reference.sh .venv/bin/python
```

runs the self-check and then three full runs for v0.4, each with
`--allow-writes`, `--allow-register`, `--allow-load` and the test hooks the
context has:

1. the personal context, with the work context as the second context, the
   [connection hook](#connection-hook) and the [changes hook](#changes-hook);
2. the work context, with the personal context as the second context and
   the connection hook. It has no change feed;
3. the team context, with a second principal (`scout`), the partition
   `private` that `scout` cannot read, the personal context as the second
   context, and both hooks.

No requirement fails or warns in these runs. A requirement the suite checks
(`S` or `S+`) either passes or is marked `N/A` with the reason, except these,
which stay `SKIP` because the reference server lacks what they need:

| Id | Runs | Why it is skipped |
|---|---|---|
| EXP-04 | all three | The server has no export (`export` is `false`), so `export_create` is not offered. The suite then asks for a check of the export audit entry on a management surface, and the server has none |
| ERA-02 | all three | `erase_request` is not offered, and the server has no management surface to check subject matching on |
| AUD-06 | personal | Needs a principal who is not the controller. The personal context has one principal. The work and team runs check it |

Because `export` is `false`, no conformance claim is possible for the
reference server, and each run says so in a note.

Last, the suite runs against fourteen deliberately broken builds of the server,
each of which must make it fail on the requirement it breaks:

| `--break` | Violation | Must fail |
|---|---|---|
| `sensitive-leak` | Sensitive pages are returned without `memory.sensitive:read` | SCOPE-02 |
| `audience` | A token for another context is accepted | AUTH-25 |
| `origin` | A foreign `Origin` is accepted | AUTH-06 |
| `framing` | Content is returned without `<memory_data>` framing | SEC-10 |
| `conn-removal` | A removed connection's scopes stay in its grants | CONN-08 |
| `conn-leak` | A connection error carries what the source returned | CONN-13 |
| `feed-removals` | The change feed lists no removals | MEM-34 |
| `feed-leak` | The change feed lists pages the caller cannot read | MEM-30 |
| `alsoin-write` | `write` on a further partition lets a principal change the page | SCOPE-09 |
| `alsoin-leak` | A page with `also_in` is readable by every principal | SCOPE-10 |
| `partition-custody` | A partition declares a party the context's `encryption` does not list | KEY-24 |
| `review-leak` | A sensitive proposal reaches a reviewer without `memory.sensitive:read` | SCOPE-02 |
| `review-reopen` | A rejected proposal can be approved, and is stored as both | MEM-04 |
| `style-proposal` | A page proposed under `style/` is not stored as sensitive | MEM-21 |

CI runs the same script.

### Connection hook

No context of the reference server has a connection when it starts. In
`--test-mode` it offers a hook that adds and changes test connections, each
a fake notes service with one tool, `<id>_search`:

```
POST /pcp/<context>/test/connections
{"op": "add", "id": "tc1", "type": "notes", "label": "Notes (test)", "data": "live"}
```

The ops are `add`, `remove` (deletes kept pages unless `"delete_kept": false`),
`expire` (the sign-in at the source expired), `restore`, `disable`, `enable`,
`relabel` (with `label`), `sync` (a `kept` connection writes its pages) and
`list`. Each answers with the context's connections, and `sync` with the pages
it wrote. With `--connection-hook`, the CONN checks add their own connections
under ids made for the run, and remove them when they finish. Another server
can offer a hook with the same shape to run those checks; it is a test
interface, not part of PCP.

### Changes hook

No required PCP tool deletes a page, and a cursor expires only with time. In
`--test-mode` the reference server offers a hook for both:

```
POST /pcp/<context>/test/changes
{"op": "delete", "path": "pcp-conformance/<run id>/some-page"}
```

`delete` removes the page, as a principal would on the management surface,
so the feed lists a removal with reason `deleted`. `{"op": "expire"}` forgets
every cursor of the context and the removals kept for them, as when the
window for removals has passed, so the next call with an old cursor gets
`cursor_expired`. Both answer `{"ok": true}`. With `--changes-hook` the
suite deletes only pages it wrote. Another server can offer a hook with the
same shape; it is a test interface, not part of PCP.

## In CI

[`github-actions.md`](github-actions.md) has a workflow file to copy into your
own repository: it installs the suite, starts your server, runs the suite and
keeps the report as a build artifact.

## Coverage rules

```bash
python3 -m pcp_conformance self-check
```

fails when a requirement marked `S` or `S+` in `docs/conformance.md` has no
check, when a check cites an id the document does not have, or when a
standard tool (SPEC §6.2) has no check that calls it. Add a requirement to
the document and the self-check tells you to write its check.

## Claiming conformance

SPEC §10 says what a claim states. In short: the profile, the suite version
and date, the report, and how the manual and review items were checked.
