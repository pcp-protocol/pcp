# PCP to Slite

A small script that copies the pages of a PCP export archive
([SPEC §8.2](../../SPEC.md)) into [Slite](https://slite.com) as notes, through
Slite's public API.

It is an example of moving a team's context out of one tool and into another
without losing who wrote each page, who approved it and when. Slite has no
field for most of that, so the script writes it into each note as a short
list that people and agents can both read.

**Status: first draft.** It passes its tests against the example archives and
a stand-in for Slite's API that follows Slite's published reference. Nobody
has run it against a real Slite workspace yet. It is not part of the
protocol and not maintained by Slite.

## Try it

Python 3.10 or later and PyYAML (`pip install pyyaml`).

See what it would do. This sends nothing and needs no key:

```bash
python3 tools/pcp_to_slite/pcp_to_slite.py examples/0.4/export/team
```

```text
Would create: 5
  + knowledge/estimates-not-advice  ->  The calculator shows estimates, never advice
  + memory/episode/12  ->  Hosting moved to the EU region
  ...
Skipped: 4
  - expired: memory/working/52
  - review state is proposed: knowledge/launch-date
  - review state is rejected: knowledge/pricing-tier
  - sensitive: knowledge/contractor-rates
Left in the archive: 1 earlier revisions, 8 audit entries.
Nothing was sent to Slite. Add --apply to do it.
```

Then do it. Make an API key in Slite (Settings, API), and pass the id of the
note or channel to import under:

```bash
SLITE_API_KEY=... python3 tools/pcp_to_slite/pcp_to_slite.py my-archive.zip --apply --parent NOTE_ID
```

Without `--parent`, Slite puts the import in the key owner's personal channel.

## What becomes what

| In the archive | In Slite |
|---|---|
| The context | One note, titled after the controller, that holds the import |
| A folder of pages (`knowledge/`, `memory/episode/`) | A note with the folder's name |
| A page | A note under its folder's note: the page's title and its Markdown body |
| `source`, `review`, `recorded_at`, `updated`, the page's path, `id` and partition | A "Provenance (imported from PCP)" list at the end of the note |
| The author, when you map principals to Slite users | The note's owner |
| An approved page, when you ask for it | The note is marked verified in Slite |

The end of an imported note looks like this:

```markdown
**Provenance (imported from PCP)**

- Written by: Dana (human:dana) (origin: user, basis: provided, client: wp-admin), 2026-09-18T10:05:00Z
- Review state: approved
- Approved by: Lee (human:lee), 2026-09-20T11:00:00Z
- Last changed: 2026-09-20T11:00:00Z
- PCP page: knowledge/estimates-not-advice (id ab-knowledge-15), partition default
- Type: semantic
- Lifecycle: validated
- Archive: example-studio, exported 2026-10-19T09:30:00Z
```

## Which pages it takes

By default: approved pages, and pages with no review block (a personal
context has none). It leaves out, and lists in its result:

- proposed and rejected pages (`--states approved,proposed` changes that);
- sensitive pages (`--include-sensitive`);
- pages past their `expires` time (`--include-expired`);
- pages a later page replaced (`--include-superseded`);
- encrypted pages (`.md.jwe`): the script never decrypts.

`--partition NAME` imports one partition only; repeat it for several. That
is how you move one project out of a team's context and leave the rest.

## Owners and verification

`--principal-map map.json` sets each note's owner to the page's author. The
file maps PCP principal ids to the email addresses those people have in
Slite:

```json
{ "human:dana": "dana@studio.example", "human:lee": "lee@studio.example" }
```

Authors who are not in the file, or not in Slite, are left alone; their name
still stands in the provenance list.

`--verify-until 2027-06-30` marks every approved page as verified in Slite
until that date. Slite records that verification as made now, by the owner
of the API key. The original approval (who, and when) is in the provenance
list, which is why the list is written whether or not you use this option.

## Running it again

The script keeps a small file, `pcp-to-slite.state.json`, that remembers
which note each page became. A second run with a newer archive updates the
notes whose pages changed, creates notes for new pages, and leaves the rest
alone. Keep the file with the archive. Without it, a second run makes a
second copy.

It never deletes or archives a note. A page that is gone from the newer
archive keeps its note.

`--report result.json` writes everything it did, page by page.

## What stays in the archive

Earlier revisions of pages, the audit log, the profile, connections,
extension data, erasure receipts and the access list. Slite's API has no
place for them. The script says how many revisions and audit entries it
left behind. Keep the archive.

Partition access is not turned into Slite permissions: who can read the
imported notes is decided by where you put them in Slite.

## Things to know

- Text taken from the archive's frontmatter is written on one line with
  Markdown characters escaped, so a page's metadata cannot add headings or
  links to a note. Page bodies are copied as they are: review an archive
  from someone else before you import it.
- Slite's reference does not say which Markdown it keeps (tables, code
  blocks). The provenance list uses plain list items for that reason.
- Slite refuses requests over 1 MB. A page that large is reported as failed.
- On a rate limit (429) or a server error the script waits and retries.
- Slite's guide and its OpenAPI file name different headers for the key.
  The script sends both; `--auth` picks one.

## Tests

```bash
python3 -m unittest discover -s tools/pcp_to_slite
```

`fake_slite.py` is the stand-in for Slite's API that the tests use.
