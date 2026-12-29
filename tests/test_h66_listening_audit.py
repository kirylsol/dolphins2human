"""Listening decisions and the H66 development boundary require no audio."""

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import h66_listening_audit as audit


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
        output = io.StringIO()
        with redirect_stdout(output):
            audit.recount()
        lines = output.getvalue().splitlines()
        self.assertIn("Neon Y vs Astra Y N U 40 1 1", lines)
        self.assertIn("Neon N vs Astra Y N U 17 31 10", lines)
        self.assertIn("All Neon N, Astra Y 5 19 29 40 69 89 95 97", lines)
        self.assertIn("A/C U vs Astra Y N U 14 3 1", lines)
