"""Listening decisions and the H66 development boundary require no audio."""

import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import h66_listening_audit as audit


def printed(function, *args):
    output = io.StringIO()
    with redirect_stdout(output):
        function(*args)
    return output.getvalue().splitlines()


class ListeningAuditTests(unittest.TestCase):
    def test_abstention_is_distinct_from_absence(self):
        self.assertEqual(audit.majority("SNU"), "U")
        self.assertEqual(audit.majority("NNU"), "N")
        self.assertEqual(audit.majority("SMN"), "Y")
        self.assertEqual(audit.majority("MYM"), "M")

    def test_development_includes_rows_without_reviewed_alerts(self):
        self.assertTrue(audit.development({"shard": "train-00000.parquet", "row": 12}))
        self.assertTrue(audit.development({"shard": "train-00000.parquet", "row": 85}))
        self.assertFalse(audit.development({"shard": "train-00000.parquet", "row": 86}))
        self.assertFalse(audit.development({"shard": "train-00001.parquet", "row": 12}))

    def test_recount_matches_independent_trial_sheet_tally(self):
        lines = printed(audit.recount)
        self.assertIn("Neon majority {'M': 30, 'N': 58, 'S': 10, 'Y': 2}", lines)
        self.assertIn("Astra {'M': 41, 'N': 32, 'S': 13, 'U': 11, 'Y': 3}", lines)
        self.assertIn("A/C Y vs Astra Y N U 34 1 0", lines)
        self.assertIn("A/C N vs Astra Y N U 9 28 10", lines)
        self.assertIn("Neon Y vs Astra Y N U 40 1 1", lines)
        self.assertIn("Neon N vs Astra Y N U 17 31 10", lines)
        self.assertIn("All Neon N, Astra Y 5 19 29 40 69 89 95 97", lines)
        self.assertIn("A/C U vs Astra Y N U 14 3 1", lines)

    def test_alert_index_supports_the_segment_figures(self):
        lines = printed(audit.segment_report, audit.load_alerts())
        self.assertEqual(lines, [
            "Alerts 100  segments 75  seconds 728.0",
            "Alerts by year {2019: 10, 2020: 3, 2021: 34, 2023: 53}",
            "Agreement 71 of 100  one segment left out 70.4% to 72.6%",
            "Disputed alerts 8  segments 7  years 2023",
        ])

    def test_altered_alert_index_is_rejected(self):
        header, first, second, *rest = audit.ALERTS.read_text().splitlines()
        rank, row, year, start, end = first.split(",")
        moved = ",".join([rank, row, year, start, str(int(end) + 11025)])
        swapped = ["1," + second.split(",", 1)[1], "2," + first.split(",", 1)[1]]
        for lines in ([moved, second, *rest], [*swapped, *rest], [first, second, *rest[:-1]]):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "alerts.csv"
                path.write_text("\n".join([header, *lines]) + "\n")
                with self.assertRaises(ValueError):
                    audit.load_alerts(path)

    def test_manifest_filters_reserves_and_checksum(self):
        def row(shard, number, year, duration):
            return {"shard": f"train-{shard}.parquet", "row": number,
                    "year": year, "duration": duration}
        manifest = {
            "segments": [row("00000", 1, 2021, 10), row("00000", 2, 2019, 20),
                         row("00000", 86, 2021, 40), row("00001", 1, 2023, 80),
                         row("00001", 2, 2020, 160)],
            "reserve": [row("00000", 3, 2021, 1), row("00001", 3, 2019, 2),
                        row("00001", 4, 2024, 4)],
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "manifest.json"
            path.write_text(json.dumps(manifest))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            lines = printed(audit.check_manifest, path, [{"row": 2, "year": 2019}], digest)
            with self.assertRaisesRegex(ValueError, "original H67"):
                audit.check_manifest(path, [{"row": 2, "year": 2019}])
            for wrong in ({"row": 2, "year": 2021}, {"row": 3, "year": 2023}):
                with self.assertRaisesRegex(ValueError, "disagree on a year"):
                    audit.check_manifest(path, [wrong], digest)
            manifest["reserve"].append(manifest["segments"][0])
            path.write_text(json.dumps(manifest))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, "Duplicate segment"):
                audit.check_manifest(path, [{"row": 2, "year": 2019}], digest)
        self.assertEqual(lines, [
            "Original  5 rows  310.0 s",
            "Development  2 rows  30.0 s",
            "With selected audio  1 rows  20.0 s",
            "2021+  3 rows  130.0 s",
            "2021+ outside development rows  2 rows  120.0 s",
            "Additional reserve under same filters  1 rows  4.0 s",
            "2021+ outside entire first shard  1 rows  80.0 s",
        ])

    def test_changing_one_vote_changes_the_recount(self):
        # One count changed from multiple to single leaves presence intact.
        with mock.patch.object(audit, "ASTRA", audit.ASTRA.replace("M", "S", 1)):
            self.assertNotIn("Astra {'M': 41, 'N': 32, 'S': 13, 'U': 11, 'Y': 3}",
                             printed(audit.recount))
