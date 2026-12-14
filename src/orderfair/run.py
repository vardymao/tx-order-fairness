"""Run the experiment and write tables, figures, and the report."""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

import matplotlib
import numpy as np

from orderfair.config import SimConfig
from orderfair.invariants import check_invariants
from orderfair.labels import RULE_ORDER
from orderfair.metrics import evaluate_condition
from orderfair.ordering import RULES
from orderfair.pdfreport import render_markdown
from orderfair.plotting import write_figures
from orderfair.reportgen import metrics_csv, readme_snapshot, results_markdown
from orderfair.simulate import CONDITIONS, materialize, order_batches, sample_skeletons

DISCLAIMER = (
    "All numbers in this section are outputs of the simulator in this repository "
    "under the recorded seed and parameters. They are not measurements of Ethereum, "
    "of any other deployed ledger, or of any DEX."
)

REPO_ROOT = Path(__file__).resolve().parents[2]
RESULTS_START = "<!-- GENERATED_RESULTS_START -->"
RESULTS_END = "<!-- GENERATED_RESULTS_END -->"
README_START = "<!-- GENERATED_SNAPSHOT_START -->"
README_END = "<!-- GENERATED_SNAPSHOT_END -->"


def run_experiment(config: SimConfig) -> dict:
    skeletons = sample_skeletons(config)
    n_attacks = sum(1 for skeleton in skeletons if skeleton.front_id is not None)
    conditions: dict[str, object] = {}
    for condition in CONDITIONS:
        batches = materialize(skeletons, condition, config)
        orders = {
            rule: order_batches(batches, rule, config) for rule in RULES
        }
        conditions[condition] = evaluate_condition(batches, orders, config)
    metrics = {
        "disclaimer": DISCLAIMER,
        "seed": config.seed,
        "numpy_version": np.__version__,
        "matplotlib_version": matplotlib.__version__,
        "config": config.to_dict(),
        "n_attacks_submitted": n_attacks,
        "n_batches_without_attack": config.n_batches - n_attacks,
        "conditions": conditions,
    }
    check_invariants(metrics, config)
    return metrics


def write_outputs(
    metrics: dict,
    out_dir: Path,
    *,
    report_path: Path | None,
    readme_path: Path | None,
    pdf_path: Path | None,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (out_dir / "metrics.csv").write_text(metrics_csv(metrics), encoding="utf-8")
    write_figures(metrics, out_dir)
    summary = results_markdown(metrics, image_prefix="")
    (out_dir / "SUMMARY.md").write_text("# Simulation results\n\n" + summary, encoding="utf-8")
    if report_path is not None:
        _splice(
            report_path,
            RESULTS_START,
            RESULTS_END,
            results_markdown(metrics, image_prefix="results/"),
        )
    if readme_path is not None:
        _splice(readme_path, README_START, README_END, readme_snapshot(metrics))
    if pdf_path is not None and report_path is not None:
        render_markdown(report_path, pdf_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Simulate order-fairness checkers and sandwich profit."
    )
    parser.add_argument("--seed", type=int, default=SimConfig.seed)
    parser.add_argument("--batches", type=int, default=SimConfig.n_batches)
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "results")
    parser.add_argument("--report", type=str, default=str(REPO_ROOT / "REPORT.md"))
    parser.add_argument("--readme", type=str, default=str(REPO_ROOT / "README.md"))
    parser.add_argument("--pdf", type=str, default=str(REPO_ROOT / "REPORT.pdf"))
    args = parser.parse_args(argv)
    config = replace(SimConfig(), seed=args.seed, n_batches=args.batches)
    metrics = run_experiment(config)
    write_outputs(
        metrics,
        args.out,
        report_path=_optional_path(args.report),
        readme_path=_optional_path(args.readme),
        pdf_path=_optional_path(args.pdf),
    )
    _print_headline(metrics)
    return 0


def _optional_path(value: str) -> Path | None:
    if value == "":
        return None
    return Path(value)


def _splice(path: Path, start: str, end: str, body: str) -> None:
    text = path.read_text(encoding="utf-8")
    if start not in text or end not in text:
        raise RuntimeError(f"{path} is missing result markers")
    prefix, rest = text.split(start, 1)
    _, suffix = rest.split(end, 1)
    path.write_text(
        prefix + start + "\n\n" + body.rstrip() + "\n\n" + end + suffix,
        encoding="utf-8",
    )


def _print_headline(metrics: dict) -> None:
    print(metrics["disclaimer"])
    print(
        f"seed={metrics['seed']} batches={metrics['config']['n_batches']} "
        f"attacks={metrics['n_attacks_submitted']}"
    )
    for condition in ("random_honest", "rushing_delay", "byzantine_reports"):
        print(f"[{condition}]")
        rules = metrics["conditions"][condition]["rules"]
        for rule in RULE_ORDER:
            row = rules[rule]
            print(
                f"  {rule:24}  RO={_fmt(row['receive_violation_rate'])}  "
                f"gap={row['worst_gap']}  "
                f"sandwich={_fmt(row['completion_rate'])}  "
                f"profit/batch={_fmt(row['mean_profit_per_batch_token_x'])}"
            )


def _fmt(value: object) -> str:
    if value is None:
        return "NA"
    return f"{float(value):.4f}"


if __name__ == "__main__":
    raise SystemExit(main())
