"""Figures for the fairness checkers and the sandwich profit.

Bars are simulation outputs. Error bars are the standard error of the
per-batch mean. The caption states that these are not measurements of a
deployed ledger.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from orderfair.labels import CONDITION_LABELS, CONDITION_ORDER, RULE_LABELS, RULE_ORDER

COLORS = {
    "leader_receive": "#4C78A8",
    "median_timestamp": "#F58518",
    "gamma_batch": "#54A24B",
    "oracle_honest_batch": "#72B7B2",
    "adversarial_reorder": "#E45756",
}


def write_figures(metrics: dict, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    fairness = out_dir / "fairness_comparison.png"
    profit = out_dir / "sandwich_profit.png"
    _fairness_figure(metrics, fairness)
    _profit_figure(metrics, profit)
    return [fairness, profit]


def _fairness_figure(metrics: dict, path: Path) -> None:
    panels = [
        (
            "receive_violation_rate",
            "Receive-order violation rate",
            "Fraction of γ-precedence pairs",
        ),
        (
            "fixed4",
            "Fixed blocks of size 4",
            "Fraction of γ-precedence pairs",
        ),
        (
            "scc",
            "Cross-component order",
            "Fraction of γ-precedence pairs",
        ),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 5.0), sharey=True)
    x = np.arange(len(CONDITION_ORDER))
    width = 0.15
    for axis, (key, title, ylabel) in zip(axes, panels):
        for offset, rule in enumerate(RULE_ORDER):
            heights = []
            errors = []
            for condition in CONDITION_ORDER:
                row = metrics["conditions"][condition]["rules"][rule]
                heights.append(_panel_value(row, key))
                errors.append(_panel_error(row, key))
            positions = x + (offset - (len(RULE_ORDER) - 1) / 2) * width
            axis.bar(
                positions,
                heights,
                width=width,
                color=COLORS[rule],
                yerr=errors,
                capsize=2,
                label=RULE_LABELS[rule],
                error_kw={"elinewidth": 0.8, "ecolor": "#333333"},
            )
        axis.set_title(title, fontsize=10)
        axis.set_ylabel(ylabel, fontsize=8)
        axis.set_xticks(x, [CONDITION_LABELS[name] for name in CONDITION_ORDER], fontsize=7.5)
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        axis.tick_params(axis="x", labelrotation=15)
    ymax = max(axis.get_ylim()[1] for axis in axes)
    axes[0].set_ylim(0, max(ymax * 1.2, 0.05))
    handles, labels = axes[0].get_legend_handles_labels()
    _finish_figure(
        fig,
        handles,
        labels,
        title=(
            f"Honest-replica fairness checkers "
            f"(seed {metrics['seed']}, γ = {metrics['config']['gamma']})"
        ),
        footer=(
            "Simulation output of this repository. Not a measurement of a deployed blockchain. "
            "Error bars on the first panel are the standard error of the per-batch rate."
        ),
        path=path,
    )


def _profit_figure(metrics: dict, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 5.0))
    x = np.arange(len(CONDITION_ORDER))
    width = 0.15
    series = [
        (
            axes[0],
            "completion_rate",
            "completion_rate_se",
            "Completed sandwiches",
            "Fraction of submitted attacks",
            True,
        ),
        (
            axes[1],
            "mean_profit_per_batch_token_x",
            "mean_profit_per_batch_se",
            "Mean sandwich profit per batch",
            "Token X per batch",
            False,
        ),
    ]
    for axis, key, err_key, title, ylabel, unit_interval in series:
        for offset, rule in enumerate(RULE_ORDER):
            heights = []
            errors = []
            for condition in CONDITION_ORDER:
                row = metrics["conditions"][condition]["rules"][rule]
                heights.append(0.0 if row[key] is None else float(row[key]))
                error = row[err_key]
                errors.append(0.0 if error is None else float(error))
            positions = x + (offset - (len(RULE_ORDER) - 1) / 2) * width
            axis.bar(
                positions,
                heights,
                width=width,
                color=COLORS[rule],
                yerr=errors,
                capsize=2,
                label=RULE_LABELS[rule],
                error_kw={"elinewidth": 0.8, "ecolor": "#333333"},
            )
        axis.set_title(title, fontsize=10)
        axis.set_ylabel(ylabel, fontsize=8)
        axis.set_xticks(x, [CONDITION_LABELS[name] for name in CONDITION_ORDER], fontsize=7.5)
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        axis.tick_params(axis="x", labelrotation=15)
        if unit_interval:
            axis.set_ylim(0, 1.08)
    handles, labels = axes[0].get_legend_handles_labels()
    _finish_figure(
        fig,
        handles,
        labels,
        title=f"Sandwich against the constant-product pool (seed {metrics['seed']})",
        footer=(
            "Simulation output of this repository. Profit is in token X of the simulated pool, not a market price. "
            "Error bars are the standard error across batches."
        ),
        path=path,
    )


def _finish_figure(fig: plt.Figure, handles, labels, *, title: str, footer: str, path: Path) -> None:
    fig.tight_layout(rect=(0.0, 0.08, 1.0, 0.80))
    fig.suptitle(title, fontsize=12, y=0.98)
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.91),
        ncol=5,
        frameon=False,
        fontsize=8,
    )
    fig.text(0.5, 0.02, footer, ha="center", va="bottom", fontsize=8, color="#333333")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _panel_value(row: dict, key: str) -> float:
    if key == "receive_violation_rate":
        value = row["receive_violation_rate"]
    elif key == "fixed4":
        value = row["fixed_block_violation_rate"].get("4", row["fixed_block_violation_rate"].get(4))
    elif key == "scc":
        value = row["cross_scc_backward_rate"]
    else:
        raise KeyError(key)
    return 0.0 if value is None else float(value)


def _panel_error(row: dict, key: str) -> float:
    if key != "receive_violation_rate":
        return 0.0
    value = row["receive_violation_rate_se"]
    return 0.0 if value is None else float(value)
