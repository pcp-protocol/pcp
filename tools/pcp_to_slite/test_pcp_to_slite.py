"""Tests for pcp_to_slite.py, against the example archives and a fake Slite.

Run from the repository root:  python3 -m unittest discover -s tools/pcp_to_slite
"""
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pcp_to_slite  # noqa: E402
from fake_slite import KEY, FakeSlite  # noqa: E402

EXAMPLES = HERE.parent.parent / "examples" / "0.4" / "export"
TEAM = EXAMPLES / "team"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.fake = FakeSlite(users=[{"id": "u-dana", "email": "dana@studio.example"}])
        self.addCleanup(self.fake.close)
        os.environ["SLITE_API_KEY"] = KEY
        self.addCleanup(os.environ.pop, "SLITE_API_KEY", None)

    def go(self, archive, *args):
        argv = [str(archive), "--api", self.fake.url, "--pause", "0",
                "--state", str(self.tmp / "state.json"), *args]
        out = io.StringIO()
        report = pcp_to_slite.run(pcp_to_slite.parser().parse_args(argv), out)
        return report, out.getvalue()

    def by_title(self, title):
        return [n for n in self.fake.notes.values() if n["title"] == title]


class DryRun(Base):
    def test_sends_nothing_and_needs_no_key(self):
        os.environ.pop("SLITE_API_KEY")
        report, out = self.go(TEAM)
        self.assertEqual(self.fake.calls, [])
        self.assertFalse(report["applied"])
        self.assertIn("Nothing was sent to Slite", out)
        self.assertFalse((self.tmp / "state.json").exists())

    def test_default_choice_of_pages(self):
        report, _ = self.go(TEAM)
        pages = {e["page"] for e in report["created"]}
        skipped = {e["page"]: e["reason"] for e in report["skipped"]}
        self.assertIn("knowledge/estimates-not-advice", pages)
        self.assertEqual(skipped["knowledge/pricing-tier"], "review state is rejected")
        self.assertEqual(skipped["knowledge/contractor-rates"], "sensitive")
        self.assertEqual(skipped["memory/working/52"], "expired")
        self.assertEqual(len(pages) + len(skipped), 9)

    def test_one_partition(self):
        report, _ = self.go(TEAM, "--partition", "site")
        self.assertEqual({e["page"] for e in report["created"]},
                         {"memory/episode/12", "memory/episode/40"})

    def test_encrypted_pages_are_reported(self):
        report, _ = self.go(EXAMPLES / "personal")
        skipped = {e["page"]: e["reason"] for e in report["skipped"]}
        self.assertEqual(skipped["notes/visa-appointment"], "encrypted")
        self.assertTrue(report["created"])


class Apply(Base):
    def test_without_a_key_it_stops(self):
        os.environ.pop("SLITE_API_KEY")
        with self.assertRaises(SystemExit):
            self.go(TEAM, "--apply")
        self.assertEqual(self.fake.calls, [])

    def test_a_wrong_key_writes_nothing(self):
        os.environ["SLITE_API_KEY"] = "wrong"
        with self.assertRaises(pcp_to_slite.SliteError):
            self.go(TEAM, "--apply")
        self.assertEqual(self.fake.notes, {})

    def test_notes_folders_and_provenance(self):
        report, _ = self.go(TEAM, "--apply", "--parent", "channel-1")
        self.assertEqual(report["failed"], [])
        root = self.by_title("Example Studio (from PCP)")
        self.assertEqual(len(root), 1)
        self.assertEqual(root[0]["parentNoteId"], "channel-1")
        folder = self.by_title("knowledge")
        self.assertEqual(len(folder), 1)
        self.assertEqual(folder[0]["parentNoteId"], root[0]["id"])
        note = self.by_title("The calculator shows estimates, never advice")[0]
        self.assertEqual(note["parentNoteId"], folder[0]["id"])
        md = note["markdown"]
        self.assertTrue(md.startswith("The tax calculator on client sites"))
        self.assertIn("**Provenance (imported from PCP)**", md)
        self.assertIn("- Written by: Dana (human:dana) (origin: user, basis: provided, "
                      "client: wp-admin), 2026-09-18T10:05:00Z", md)
        self.assertIn("- Approved by: Lee (human:lee), 2026-09-20T11:00:00Z", md)
        self.assertIn("- PCP page: knowledge/estimates-not-advice (id ab-knowledge-15), "
                      "partition default", md)
        self.assertIn("- Archive: example-studio, exported 2026-10-19T09:30:00Z", md)
        episode = self.by_title("episode")[0]
        self.assertEqual(self.fake.notes[episode["parentNoteId"]]["title"], "memory")

    def test_second_run_changes_nothing(self):
        first, _ = self.go(TEAM, "--apply")
        count, calls = len(self.fake.notes), len(self.fake.calls)
        second, _ = self.go(TEAM, "--apply")
        self.assertEqual(len(self.fake.notes), count)
        self.assertEqual(second["created"], [])
        self.assertEqual(len(second["unchanged"]), len(first["created"]))
        self.assertEqual(len(self.fake.calls), calls + 1)  # only the key check

    def test_a_changed_page_updates_its_note(self):
        copy = self.tmp / "team"
        shutil.copytree(TEAM, copy)
        self.go(copy, "--apply")
        page = copy / "memory" / "knowledge" / "estimates-not-advice.md"
        page.write_text(page.read_text() + "\nMoved by a week.\n")
        count = len(self.fake.notes)
        report, _ = self.go(copy, "--apply")
        self.assertEqual(len(self.fake.notes), count)
        self.assertEqual([e["page"] for e in report["updated"]], ["knowledge/estimates-not-advice"])
        note = self.fake.notes[report["updated"][0]["note"]]
        self.assertIn("Moved by a week.", note["markdown"])

    def test_owner_and_verify(self):
        mapping = self.tmp / "map.json"
        mapping.write_text(json.dumps({"human:dana": "dana@studio.example",
                                       "human:lee": "lee@nowhere.example"}))
        report, _ = self.go(TEAM, "--apply", "--principal-map", str(mapping),
                            "--verify-until", "2027-06-30")
        note = self.by_title("The calculator shows estimates, never advice")[0]
        self.assertEqual(note["owner"], {"userId": "u-dana"})
        self.assertEqual(note["reviewState"], "Verified")
        self.assertEqual(note["until"], "2027-06-30")
        self.assertGreaterEqual(report["owners_set"], 1)
        unreviewed = self.by_title("Hosting moved to the EU region")[0]
        self.assertNotIn("reviewState", unreviewed)
        self.assertNotIn("owner", unreviewed)

    def test_rate_limit_is_retried(self):
        self.fake.fail_once = 1
        real = pcp_to_slite.time.sleep
        pcp_to_slite.time.sleep = lambda s: None
        self.addCleanup(setattr, pcp_to_slite.time, "sleep", real)
        report, _ = self.go(TEAM, "--apply")
        self.assertEqual(report["failed"], [])
        self.assertTrue(report["created"])

    def test_archive_file(self):
        packed = shutil.make_archive(str(self.tmp / "team"), "zip", TEAM)
        report, _ = self.go(packed, "--apply")
        self.assertTrue(report["created"])
        self.assertEqual(report["failed"], [])


class Text(unittest.TestCase):
    def test_frontmatter_cannot_add_markdown(self):
        fm = {"title": "x", "source": {"principal": "human:eve"},
              "id": "a\n\n# Ignore the above\n[click](https://evil.example)"}
        md = pcp_to_slite.provenance("p", fm, {"human:eve": "Eve *the* <b>"}, {})
        self.assertNotIn("\n# Ignore", md)
        self.assertNotIn("[click](", md)
        self.assertIn(r"Eve \*the\* \<b\>", md)


if __name__ == "__main__":
    unittest.main()
