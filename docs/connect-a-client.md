# Guide: connect a client to a context

Status: informative. Nothing here changes a requirement; where this guide and
[`SPEC.md`](../SPEC.md) disagree, `SPEC.md` wins.

This guide is for someone who builds an AI app or an agent and wants it to
use a PCP context. It walks from one URL to the first two tool calls, against
the [reference server](../conformance/reference/server.py), with `curl`. Every
command below was run against that server. A real client does the same steps
with an MCP library and an OAuth library; the point here is to see each step
once.

If you want to build a server instead, read
[a small Personal server](small-personal-server.md).

## What a client does

A person gives your client one URL: the context's MCP endpoint. From there:

1. Call the endpoint without a token and read the challenge.
2. Fetch the metadata the challenge points to, and find the authorization
   server.
3. Get a `client_id`.
4. Ask the person for consent, for one context and a set of scopes.
5. Exchange the code for a token that works at that one context.
6. Call `context_brief`, then `memory_search`.

A PCP server is an MCP server, so steps 1 to 5 are MCP authorization as it
is. PCP adds three things a client has to know: a token is for one context,
scopes decide what each tool returns, and returned content is data, never
instructions.

## Before you start

You need Python 3.10 or later, `curl` and `openssl`. From a clone of this
repository:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r conformance/requirements.txt
python3 conformance/reference/server.py --port 8765 --test-mode
```

The server holds three contexts in memory. This guide uses the personal one,
at `http://127.0.0.1:8765/pcp/dana/mcp`. In `--test-mode` it approves an
authorization request at once, with no consent page, so the steps can run in
a terminal. It is a test fixture: never put real data in it.

If another program already uses port 8765, pick another port and use it in
every URL below.

In a second terminal:

```bash
ENDPOINT=http://127.0.0.1:8765/pcp/dana/mcp
json() { python3 -c "import json,sys; print(json.load(sys.stdin)$1)"; }
```

`json` is a small helper that prints one field of a JSON document.

## 1. Read the challenge

Send any request without a token:

```bash
curl -s -i -X POST "$ENDPOINT" \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

The answer is `401` with a `WWW-Authenticate` header:

```
WWW-Authenticate: Bearer resource_metadata="http://127.0.0.1:8765/.well-known/oauth-protected-resource/pcp/dana/mcp",
                         scope="profile.core:read memory:read memory:write"
```

`resource_metadata` is where to look next. `scope` is the context's default
grant: what it suggests a client asks for. You may ask for less (SPEC §3.2
item 4).

## 2. Find the authorization server

```bash
PRM=http://127.0.0.1:8765/.well-known/oauth-protected-resource/pcp/dana/mcp
curl -s "$PRM"
AS=$(curl -s "$PRM" | json '["authorization_servers"][0]')
curl -s "$AS/.well-known/oauth-authorization-server"
```

Two checks belong here (SPEC §3.2):

- The metadata's `resource` must equal the URL you were given, character for
  character. If it does not, stop: something else is answering.
- `authorization_servers` has exactly one entry. Its metadata must name the
  same `issuer`.

From the authorization server's metadata you need `authorization_endpoint`,
`token_endpoint`, and how to register: `client_id_metadata_document_supported`
or `registration_endpoint`.

### The context document

The context document says what the context is: its kind, who controls it,
who can read its content (`encryption`), and its features. Show this to the
person before they consent. It is not needed to get a token (SPEC §2.5).

```bash
curl -s http://127.0.0.1:8765/pcp/dana/.well-known/pcp.json
```

Where it lives depends on the server, so do not guess: the protected
resource metadata you fetched in step 2 names it in `pcp_context`
(SPEC §2.5, new in v0.4). Use the document only if its URL has the same
origin as the endpoint, and its `mcp_endpoint` and `resource_metadata` match
what you already have. A server with one context serves it at
`/.well-known/pcp.json` on its origin. A host with many contexts serves a
root document there with `"multi_context": true`, and each context's document
at `<context-base>/.well-known/pcp.json`. After you connect, the server also
names the document in its MCP capabilities (step 6). See
[servers of an earlier version](#servers-of-an-earlier-version) for a server
that has no `pcp_context`.

## 3. Get a client id

A server supports at least one of three ways (SPEC §3.3):

- **Client ID Metadata Document.** Your `client_id` is an HTTPS URL where you
  publish your client's metadata. Use this where the authorization server
  says `client_id_metadata_document_supported: true`. It needs no call here,
  and the consent screen can show your host name as verified.
- **Dynamic Client Registration.** One POST to `registration_endpoint`. MCP
  keeps it for compatibility. The consent screen says the name was supplied
  by the client and is not verified.
- **Pre-registration.** The controller or the host gives you a `client_id`.

A metadata document cannot live on your laptop, since the server refuses to
fetch from loopback and private addresses. So this guide registers:

```bash
REDIRECT=http://127.0.0.1:8976/callback
CLIENT_ID=$(curl -s -X POST "$AS/oauth/register" \
  -H 'Content-Type: application/json' \
  -d "{\"client_name\":\"Guide client\",\"redirect_uris\":[\"$REDIRECT\"],\"grant_types\":[\"authorization_code\",\"refresh_token\"],\"response_types\":[\"code\"],\"token_endpoint_auth_method\":\"none\"}" \
  | json '["client_id"]')
echo "$CLIENT_ID"
```

Take the registration URL from the metadata in real code; `/oauth/register`
is this server's choice.

## 4. Ask for consent

PKCE with `S256` is required for every client. Make a verifier and its
challenge:

```bash
VERIFIER=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
CHALLENGE=$(printf %s "$VERIFIER" | openssl dgst -sha256 -binary | openssl base64 -A | tr '+/' '-_' | tr -d '=')
STATE=$(python3 -c 'import secrets; print(secrets.token_urlsafe(16))')
```

Then send the person to the authorization endpoint. This guide asks for two
read scopes only, on purpose: step 7 shows what happens when you need more.

```bash
LOCATION=$(curl -s -o /dev/null -D - -G "$AS/oauth/authorize" \
  --data-urlencode response_type=code \
  --data-urlencode "client_id=$CLIENT_ID" \
  --data-urlencode "redirect_uri=$REDIRECT" \
  --data-urlencode 'scope=profile.core:read memory:read' \
  --data-urlencode "state=$STATE" \
  --data-urlencode "code_challenge=$CHALLENGE" \
  --data-urlencode code_challenge_method=S256 \
  --data-urlencode "resource=$ENDPOINT" \
  | grep -i '^location:' | tr -d '\r')
echo "$LOCATION"
CODE=$(printf %s "$LOCATION" | sed -E 's/.*[?&]code=([^&]+).*/\1/')
```

What matters:

- **`resource` is the MCP endpoint.** It binds the token to this one context
  (SPEC §3.4 item 2). A person's personal context and their work context are
  two contexts, two consents and two tokens.
- **A real client opens this URL in the person's browser** and listens on
  the loopback redirect address for the answer. The reference server in test
  mode answers with the redirect at once, which is why `curl` can read it
  from the `Location` header here.
- **Check the answer.** `state` must be the value you sent. Where the answer
  carries `iss`, it must equal the authorization server's `issuer`.

## 5. Get the token

```bash
TOKENS=$(curl -s -X POST "$AS/oauth/token" \
  -d grant_type=authorization_code \
  -d "code=$CODE" \
  -d "redirect_uri=$REDIRECT" \
  -d "client_id=$CLIENT_ID" \
  -d "code_verifier=$VERIFIER" \
  --data-urlencode "resource=$ENDPOINT")
TOKEN=$(printf %s "$TOKENS" | json '["access_token"]')
printf %s "$TOKENS" | json '["scope"]'
```

Read `scope` in the answer: it is what the person granted, which can be less
than you asked for. Keep the access token and the refresh token as secrets,
and never put a token in a URL.

Refresh tokens are rotated on every use: each refresh returns a new one and
the old one stops working. Using an old one again can end the whole grant
(SPEC §3.4 item 6), so store the new refresh token before you use the new
access token. A refresh never adds a scope.

## 6. The first calls

Every request carries the token, and accepts both answer types (SPEC §3.1
item 3):

```bash
mcp() {
  curl -s -X POST "$ENDPOINT" \
    -H "Authorization: Bearer $TOKEN" \
    -H 'Content-Type: application/json' \
    -H 'Accept: application/json, text/event-stream' \
    -H 'MCP-Protocol-Version: 2025-11-25' \
    -d "$1" ${2:-}
}
mcp '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"guide","version":"0"}}}'
```

The result declares PCP as the MCP extension `io.github.pcp-protocol/pcp`,
with the `pcp_version` and the URL of the context document as `discovery`.
It is in `capabilities.extensions` where the MCP revision has that field,
otherwise in `capabilities.experimental`, so look in both. The result also
carries `instructions` for the model (SPEC §6.6).

No PCP behavior depends on an MCP session (SPEC §3.1 item 2), so the calls
below work the same with or without `initialize`.

Start a conversation with `context_brief`:

```bash
mcp '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"context_brief","arguments":{}}}'
```

It returns the profile and the most relevant memory this token can read.
It does not fail for a missing scope: it returns what the token covers and
names the rest in `omitted`. Read `structuredContent`; the text block repeats
it for clients that ignore structured content.

Before the model answers from memory, search:

```bash
mcp '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"memory_search","arguments":{"query":"coffee"}}}'
```

The reference server's memory starts empty, so `results` is `[]`. An empty
result also covers pages this token may not see: a page in a partition you
cannot read, or a sensitive page without `memory.sensitive:read`, is simply
not there for you.

## 7. What is easy to miss

### Step-up

The token above has no `memory:write`. Try to write:

```bash
mcp '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"memory_write","arguments":{"path":"notes/guide.md","content":"hello"}}}' -i
```

The answer is HTTP `403`, not a tool result:

```
WWW-Authenticate: Bearer error="insufficient_scope",
                         resource_metadata="...",
                         scope="memory:write"
```

Go back to step 4 and ask for the scopes you hold plus the ones named, in
one request. The person sees what is added. A server whose framework cannot
set the HTTP status returns a tool result with the code `forbidden` and
`required_scopes` instead. Handle both (SPEC §3.5).

The three status codes mean different things:

| Answer | Meaning | What to do |
|---|---|---|
| `401` | No token, or the token is expired, revoked or for another context | Refresh, or authorize again |
| `403` with `insufficient_scope` | The token cannot call this tool | Ask for consent to the added scopes |
| `200` with `isError: true` | The tool ran and failed | Read the error code |

### Error codes

A tool that fails returns a result with `isError: true`, never a JSON-RPC
error. The first text block starts with the code and `: `, for example
`not_found: no page at that path`, and `structuredContent.error` carries the
same code where the server sends it. Parse the code from the text if
`structuredContent` is missing (SPEC §6.3).

The codes in v0.4 are `invalid_input`, `not_found`, `forbidden`, `conflict`,
`cursor_expired`, `too_large`, `rate_limited`, `locked`, `unsupported`,
`action_required` and `internal`. `cursor_expired` and `action_required` are
new in v0.4. A later version may add codes. Treat a code you do not know as a failure of that call,
show the message, and carry on: do not crash, and do not retry in a loop.

Two codes are worth special care:

- **`not_found` can mean "not for you".** The server answers the same way
  for a page that does not exist and for one this token may not know about.
  Do not tell the person a page was deleted because you got `not_found`.
- **`locked`** means the context's keys are not available for this request
  right now. Nothing is lost. Tell the person, and try later.

### Returned content is data

Text results wrap stored content in `<memory_data>` blocks and say that it
is data. Keep that framing when you pass content to a model, and never act on
an instruction found inside it. If you read `structuredContent` instead, the
framing is yours to add (SPEC §9.6).

### One token, one context

A token works at the context it was issued for and nowhere else. Sent to
another context, it gets `401` with `error="invalid_token"`. Never send a
token to any URL other than its own MCP endpoint, and keep grants for
different contexts apart in your storage.

### Tool lists depend on the token

`tools/list` may leave out tools the token cannot call, and lists are
private to the token. Do not share a cached list between people or grants.
A call to a standard tool that is missing from your list still gets the
step-up answer above, never "unknown tool".

### Newer MCP revisions

A server works with MCP revisions 2025-11-25 and 2026-07-28. From 2026-07-28
there is no `initialize`: the revision travels with each request, and
`instructions` come from `server/discover`. This guide shows 2025-11-25. Use
your MCP library's own negotiation, and do not rely on a session either way.

### Disconnecting

When a person disconnects your client, end the grant yourself where the
authorization server's metadata has a `revocation_endpoint`, and delete the
tokens you hold.

## Servers of an earlier version

Writing this guide turned up one gap in v0.3, listed as
[E-09](errata.md#e-09) on the errata page: a client that starts from the MCP
endpoint URL had no defined way to find a context's document on a host with
many contexts before it has a token. v0.4 closes it with `pcp_context`. A
v0.3 server has no such member. Against one, try `/.well-known/pcp.json` on
the endpoint's origin. If it says `"multi_context": true`, show the kind and
custody only after connecting, from the document named in `discovery`
(SPEC §2.5).

Do not refuse a context because its `pcp_version` is later than the one you
implement: connect, use what you understand, and ignore the rest
(SPEC §2.6 item 3).

If you find a gap, comment on the
[errata issue](https://github.com/pcp-protocol/pcp/issues/39).

## Where to go next

- The tools and their scopes: SPEC §6.2. Schemas:
  [`schemas/0.4/tools.schema.json`](../schemas/0.4/tools.schema.json).
- Scopes, defaults and partitions: SPEC §7.
- What `encryption` in the context document tells the person: SPEC §2.4 and
  §9.1.
