"""End-to-end properties of a short seeded run, and the PDF renderer."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orderfair.config import SimConfig
from orderfair.invariants import check_invariants
from orderfair.pdfreport import render_markdown
from orderfair.run import main, run_experiment


class ExperimentTests(unittest.TestCase):
    def test_short_run_is_reproducible_and_obeys_the_checkers(self) -> None:
        config = replace(SimConfig(), n_batches=12, seed=7)
        first = run_experiment(config)
        second = run_experiment(config)
        self.assertEqual(first, second)
        check_invariants(first, config)
        self.assertGreater(first["n_attacks_submitted"], 0)
        rushing = first["conditions"]["rushing_delay"]["rules"]
        for row in rushing.values():
            self.assertEqual(row["n_completed"], row["n_attacks"])
        random_rules = first["conditions"]["random_honest"]["rules"]
        gamma = random_rules["gamma_batch"]
        self.assertEqual(gamma["n_orders_equal_oracle"], gamma["n_batches"])
        self.assertEqual(gamma["native_block_violations"], 0)
        oracle = first["conditions"]["byzantine_reports"]["rules"]["oracle_honest_batch"]
        self.assertEqual(oracle["native_block_violations"], 0)

    def test_cli_writes_tables_without_touching_the_report(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            note = root / "note.md"
            note.write_text(
                "# Title\n\nA γ checker.\n\n"
                "| Rule | Rate |\n| --- | ---: |\n| Leader | 0.5 |\n\n"
                "<!-- GENERATED_RESULTS_START -->\npending\n<!-- GENERATED_RESULTS_END -->\n",
                encoding="utf-8",
            )
            out = root / "out"
            code = main(
                [
                    "--seed",
                    "3",
                    "--batches",
                    "4",
                    "--out",
                    str(out),
                    "--report",
                    str(note),
                    "--readme",
                    "",
                    "--pdf",
                    str(root / "note.pdf"),
                ]
            )
            self.assertEqual(code, 0)
            payload = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
            self.assertIn("random_honest", payload["conditions"])
            self.assertTrue((out / "metrics.csv").is_file())
            self.assertTrue((out / "fairness_comparison.png").stat().st_size > 1000)
            self.assertTrue((out / "sandwich_profit.png").stat().st_size > 1000)
            rendered = note.read_text(encoding="utf-8")
            self.assertIn("RO violation", rendered)
            self.assertNotIn("pending", rendered)
            self.assertGreater((root / "note.pdf").stat().st_size, 1000)

    def test_markdown_pdf_embeds_a_line(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "tiny.md"
            source.write_text("# Heading\n\nGamma γ and a bound B = 0.\n", encoding="utf-8")
            target = root / "tiny.pdf"
            render_markdown(source, target)
            self.assertTrue(target.is_file())
            self.assertGreater(target.stat().st_size, 500)


if __name__ == "__main__":
    unittest.main()
