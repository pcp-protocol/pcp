# PCP Extension Registry

Two kinds of extension are registered here:

- **Profile namespaces** hold everything the core profile deliberately
  excludes. Each one is a JSON Schema, a scope pair (`profile.<ns>:read` and
  `:write`) and a storage partition (SPEC §4.5).
- **Tool extensions** add tools that do not change what memory means. Each
  one has a reverse-DNS id, a tool part and an `ext.<part>` scope pair
  (SPEC §6.5).

## Profile namespaces

| Namespace | Status | Schema | Sensitivity class |
|---|---|---|---|
| `pcp.health` | Draft (reference example) | [`../schemas/0.3/pcp.health.schema.json`](../schemas/0.3/pcp.health.schema.json) | **Special category**: SHOULD use a separate encryption key |
| `pcp.residency` | Draft | [`../schemas/0.4/pcp.residency.schema.json`](../schemas/0.4/pcp.residency.schema.json) | **Special category**: citizenship(s), visas, residency and tax status. SHOULD use a separate encryption key |
| `pcp.legal` | Draft | [`../schemas/0.4/pcp.legal.schema.json`](../schemas/0.4/pcp.legal.schema.json) | High: matters, contracts of record, attorney contacts |
| `pcp.family` | Draft | [`../schemas/0.4/pcp.family.schema.json`](../schemas/0.4/pcp.family.schema.json) | High: family structure, dependents, key dates, emergency contacts |
| `pcp.finance` | Draft | [`../schemas/0.4/pcp.finance.schema.json`](../schemas/0.4/pcp.finance.schema.json) | High: account references (never credentials), obligations, advisors |
| `pcp.home` | Draft | [`../schemas/0.4/pcp.home.schema.json`](../schemas/0.4/pcp.home.schema.json) | Medium: addresses, household, vehicles |

"Draft" means the schema is published and a server may use the namespace.
A draft can still change in a later v0.x, with migration notes. "Reserved"
means the namespace and its sensitivity class are fixed by this registry, and
**no server may store or return data in it until its schema is published
here** (SPEC §4.6 rule 5). No `pcp.*` namespace is reserved without a schema
today.

Each schema has an example under
[`examples/0.4/profile/`](../examples/0.4/profile/), and one under `invalid/`
that must fail: a full passport number, a full card number, a door code.

### What goes where

Some facts could sit in two namespaces. Rule 1 below decides, and these are
the cases the schemas settle:

| Fact | Namespace | Why |
|---|---|---|
| Tax residency and tax numbers (as references) | `pcp.residency` | It follows from where a person lives, and it is the more sensitive of the two |
| Tax payments and their due dates | `pcp.finance` | An obligation like any other |
| Health insurance | `pcp.health` | Already there in v0.3 |
| Other insurance | `pcp.finance` (the policy as an obligation), `pcp.home` (the provider of a home policy) | |
| Family members who live in the home | `pcp.family` | `pcp.home` holds counts only |
| Custody, guardianship or inheritance arrangements | `pcp.legal` | They are legal matters |
| Health data of a family member | Nowhere in this person's profile | It is another person's special-category data |
| Balances and transactions | Nowhere in the profile | They change daily: a connection supplies them (SPEC §6.4) |

## Tool extension slots (v0.3)

| Slot | Tool part | Status | Owner |
|---|---|---|---|
| Shared documents (outlines, sections, leases, versions, stages, section review) | `doc` | Reserved, unfilled | Proposed by the implementers who need it |
| Handoffs between principals | `handoff` | Reserved, unfilled | Proposed by the implementers who need it |

A slot is filled by a PR that adds the extension's id, its tools with input
and output schemas, its scopes, and how its data appears in an export
(SPEC §8.5): the files under `extensions/<id>/` and their schemas, how
records reference pages (by path or `id`), and how each record carries its
partition and provenance. The team example archive
([`examples/0.3/export/team/`](../examples/0.3/export/team/)) shows one
handoff record under a placeholder id.

## Authoring rules

1. **One concern per namespace.** If a field could plausibly belong to two
   namespaces, it belongs to the more sensitive one.
2. **References, not secrets.** Extensions store facts and references (a
   policy number *reference*, an account *alias*), never credentials, tokens,
   or full identifiers usable for fraud on their own.
3. **`additionalProperties: false`.** Profile namespaces are strict schemas;
   free text goes in designated `notes` fields, and unbounded narrative goes
   in memory, not the profile.
4. **Third-party namespaces and extensions** use reverse-DNS prefixes
   (`com.example.pets`). The `pcp.*` prefix is assigned only through this
   registry.
5. **Sensitivity class is normative.** Special-category namespaces inherit
   the encryption requirements of SPEC §4.6 and §9.

## Proposing an extension

Open a PR adding a row to this registry and a schema in `schemas/<version>/`,
with a short rationale: what user story requires an *assistant* to know
this, and why memory pages are not the right home for it.
