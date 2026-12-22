import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import tried  # noqa: E402

PAGE = "---\nid: T09\ntitle: Test track\nneeds: a test\n---\n# T09\n"
RECORD = ("---\ndate: 2026-12-21\nid: T09\nowner: @someone\npr: 7\nquestion: Does it work?\n"
          "result: No better than the null\nverdict: failed\nsources: none\n---\nnotes\n")


class TriedTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.root = Path(self.tmp.name)
        (root / ".tried").mkdir()
        (root / ".tried" / "config.json").write_text(json.dumps(
            {"tracks": ["theories/current/*.md"], "records": "records/entries/*.md"}))
        (root / "theories" / "current").mkdir(parents=True)
        (root / "theories" / "current" / "t09.md").write_text(PAGE)
        (root / "records" / "entries").mkdir(parents=True)
        (root / "records" / "entries" / "2026-12-21-t09.md").write_text(RECORD)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            tried.main(["--root", str(self.root), *args])
        return out.getvalue()

    def test_reads_track_pages_and_records(self):
        log = tried.load(self.root)
        t = log["tracks"][0]
        self.assertEqual(t["id"], "T09")
        self.assertEqual(t["attempts"][0]["status"], "failed")
        self.assertIn("No better", t["attempts"][0]["parts"]["stopped"])

    def test_claim_leases_and_warns(self):
        self.run_cli("claim", "T09", "--by", "alice")
        self.assertEqual(tried.load(self.root)["tracks"][0]["state"], "leased")
        self.assertIn("alice holds T09", self.run_cli("claim", "T09", "--by", "bob"))

    def test_log_warns_about_a_similar_failure_and_links_record(self):
        out = self.run_cli("log", "T09", "--slug", "does it work again", "--by", "carol")
        self.assertIn("Heads-up", out)
        f = next((self.root / ".tried" / "T09" / "attempts").glob("*.md"))
        f.write_text(f.read_text().replace("record:", "record: records/entries/2026-12-21-t09.md"))
        attempts = tried.load(self.root)["tracks"][0]["attempts"]
        self.assertEqual(len(attempts), 1)  # the linked record is not shown twice
        self.assertEqual(attempts[0]["by"], "carol")

    def test_search_finds_records(self):
        self.assertIn("1 match", self.run_cli("search", "null"))


if __name__ == "__main__":
    unittest.main()
