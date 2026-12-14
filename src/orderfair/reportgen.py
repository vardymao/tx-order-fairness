"""Markdown tables written from a metrics dictionary.

Every sentence that compares rules uses only values present in ``metrics``.
"""

from __future__ import annotations

from orderfair.labels import CONDITION_LABELS, CONDITION_ORDER, RULE_LABELS, RULE_ORDER


def results_markdown(metrics: dict, *, image_prefix: str) -> str:
    lines: list[str] = []
    lines.append(metrics["disclaimer"])
    lines.append("")
    lines.append(
        f"Seed `{metrics['seed']}`. NumPy {metrics['numpy_version']}. "
        f"Matplotlib {metrics['matplotlib_version']}."
    )
    lines.append("")
    lines.append("### Recorded parameters")
    lines.append("")
    config = metrics["config"]
    for key in (
        "n_batches",
        "n_nonswap",
        "n_replicas",
        "n_byzantine",
        "leader",
        "gamma",
        "sensitivity_gamma",
        "delta_min",
        "delta_max",
        "react_time",
        "observe_delay",
        "back_gap",
        "reserve_x",
        "reserve_y",
        "fee",
        "victim_size_min",
        "victim_size_max",
        "block_size",
        "attack_grid",
        "rushing_front_strictly_before_victim",
    ):
        lines.append(f"- `{key}`: {config[key]}")
    lines.append("")
    lines.append(
        f"Submitted sandwiches: {metrics['n_attacks_submitted']} of "
        f"{config['n_batches']} batches. "
        f"Batches with no profitable attack: {metrics['n_batches_without_attack']}."
    )
    lines.append("")
    for condition in CONDITION_ORDER:
        payload = metrics["conditions"][condition]
        lines.extend(_condition_section(condition, payload))
    lines.extend(_sensitivity_section(metrics))
    lines.append("### Figures")
    lines.append("")
    lines.append(
        f"![Receive-order, fixed-block, and SCC-block checkers]"
        f"({image_prefix}fairness_comparison.png)"
    )
    lines.append("")
    lines.append(
        f"![Sandwich completion and profit]({image_prefix}sandwich_profit.png)"
    )
    lines.append("")
    return "\n".join(lines)


def readme_snapshot(metrics: dict) -> str:
    lines = [
        metrics["disclaimer"],
        "",
        f"Default run, seed `{metrics['seed']}`, γ = `{metrics['config']['gamma']}`, "
        f"{metrics['config']['n_batches']} batches, "
        f"{metrics['n_attacks_submitted']} submitted sandwiches.",
        "",
        "| Condition | Rule | Receive-order violation | Sandwich completion | Mean profit / batch (token X) |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for condition in CONDITION_ORDER:
        rules = metrics["conditions"][condition]["rules"]
        for rule in RULE_ORDER:
            row = rules[rule]
            lines.append(
                "| "
                + " | ".join(
                    [
                        CONDITION_LABELS[condition],
                        RULE_LABELS[rule],
                        _rate(row["receive_violation_rate"]),
                        _rate(row["completion_rate"]),
                        _num(row["mean_profit_per_batch_token_x"]),
                    ]
                )
                + " |"
            )
    lines.append("")
    lines.append(
        "The full definitions, algorithms, and the rest of the tables are in `REPORT.md`. "
        "Regenerate everything with `python -m orderfair.run`."
    )
    lines.append("")
    return "\n".join(lines)


def metrics_csv(metrics: dict) -> str:
    header = [
        "condition",
        "rule",
        "n_receive_edges",
        "n_receive_violations",
        "receive_violation_rate",
        "worst_gap",
        "satisfies_gamma_0",
        "satisfies_gamma_4",
        "fixed_block_4_rate",
        "cross_scc_backward_rate",
        "native_block_violations",
        "honest_send_inversion_rate",
        "all_send_inversion_rate",
        "n_attacks",
        "n_completed",
        "completion_rate",
        "front_before_victim_rate",
        "mean_profit_per_batch_token_x",
        "mean_profit_per_completed_token_x",
        "total_round_trip_profit_token_x",
        "mean_victim_output_loss_token_y",
        "mean_excess_backedge_over_dbw",
        "n_orders_equal_oracle",
        "n_orders_equal_adversarial",
    ]
    lines = [",".join(header)]
    for condition in CONDITION_ORDER:
        rules = metrics["conditions"][condition]["rules"]
        for rule in RULE_ORDER:
            row = rules[rule]
            values = [
                condition,
                rule,
                row["n_receive_edges"],
                row["n_receive_violations"],
                _csv(row["receive_violation_rate"]),
                _csv(row["worst_gap"]),
                row["satisfies_bounded"]["0"],
                row["satisfies_bounded"]["4"],
                _csv(row["fixed_block_violation_rate"].get("4")),
                _csv(row["cross_scc_backward_rate"]),
                _csv(row["native_block_violations"]),
                _csv(row["honest_send_inversion_rate"]),
                _csv(row["all_send_inversion_rate"]),
                row["n_attacks"],
                row["n_completed"],
                _csv(row["completion_rate"]),
                _csv(row["front_before_victim_rate"]),
                _csv(row["mean_profit_per_batch_token_x"]),
                _csv(row["mean_profit_per_completed_token_x"]),
                _csv(row["total_round_trip_profit_token_x"]),
                _csv(row["mean_victim_output_loss_token_y"]),
                _csv(row["mean_excess_backedge_over_dbw"]),
                row["n_orders_equal_oracle"],
                row["n_orders_equal_adversarial"],
            ]
            lines.append(",".join(str(value) for value in values))
    return "\n".join(lines) + "\n"


def _condition_section(condition: str, payload: dict) -> list[str]:
    rules = payload["rules"]
    graph = payload["graph"]
    sample = rules["leader_receive"]
    lines = [
        f"### {CONDITION_LABELS[condition]}",
        "",
        (
            f"Honest γ-precedence pairs: {sample['n_receive_edges']}. "
            f"Submitted attacks: {sample['n_attacks']}."
        ),
        "",
        _graph_sentence(graph),
        "",
        "| Rule | RO violation | Worst gap | (γ, 0) | Fixed block 4 | Cross-SCC | Honest send inversion |",
        "| --- | ---: | ---: | --- | ---: | ---: | ---: |",
    ]
    for rule in RULE_ORDER:
        row = rules[rule]
        lines.append(
            "| "
            + " | ".join(
                [
                    RULE_LABELS[rule],
                    _rate(row["receive_violation_rate"]),
                    _int(row["worst_gap"]),
                    "yes" if row["satisfies_bounded"]["0"] else "no",
                    _rate(row["fixed_block_violation_rate"].get("4")),
                    _rate(row["cross_scc_backward_rate"]),
                    _rate(row["honest_send_inversion_rate"]),
                ]
            )
            + " |"
        )
    lines.append("")
    lines.append(
        "| Rule | Front before victim | Completed | Completion | Profit / batch (X) | Victim loss / batch (Y) |"
    )
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for rule in RULE_ORDER:
        row = rules[rule]
        lines.append(
            "| "
            + " | ".join(
                [
                    RULE_LABELS[rule],
                    _rate(row["front_before_victim_rate"]),
                    f"{row['n_completed']}/{row['n_attacks']}",
                    _rate(row["completion_rate"]),
                    _num(row["mean_profit_per_batch_token_x"]),
                    _num(row["mean_victim_output_loss_token_y"]),
                ]
            )
            + " |"
        )
    lines.append("")
    lines.extend(_facts(rules, graph))
    lines.append("")
    return lines


def _facts(rules: dict, graph: dict) -> list[str]:
    sentences = [
        _extreme_sentence(rules, "receive_violation_rate", "receive-order violation rate"),
        _extreme_sentence(rules, "completion_rate", "sandwich completion rate"),
        _extreme_sentence(
            rules, "mean_profit_per_batch_token_x", "mean sandwich profit per batch"
        ),
        _extreme_sentence(rules, "worst_gap", "worst positional gap"),
        _extreme_sentence(
            rules,
            "honest_send_inversion_rate",
            "honest submission-order inversion rate",
        ),
    ]
    completions = [
        rules[rule]["completion_rate"]
        for rule in RULE_ORDER
        if rules[rule]["completion_rate"] is not None
    ]
    if completions and all(abs(value - 1.0) <= 1e-12 for value in completions):
        sentences.append(
            "Every ordering rule completed every submitted sandwich in this condition."
        )
    oracle = rules["oracle_honest_batch"]
    if oracle["native_block_violations"] == 0:
        sentences.append(
            "The honest-oracle batch rule recorded 0 native block-order violations "
            "against the honest precedence graph."
        )
    gamma = rules["gamma_batch"]
    if gamma["n_orders_equal_oracle"] == gamma["n_batches"]:
        sentences.append(
            "Gamma-batch on reported timestamps produced the same order as the "
            f"honest oracle on all {gamma['n_batches']} batches."
        )
    else:
        sentences.append(
            "Gamma-batch on reported timestamps matched the honest oracle on "
            f"{gamma['n_orders_equal_oracle']} of {gamma['n_batches']} batches."
        )
    if gamma["native_block_violations"] == 0:
        sentences.append(
            "Gamma-batch's own blocks recorded 0 violations of the honest block-order checker."
        )
    else:
        sentences.append(
            "Gamma-batch's own blocks recorded "
            f"{gamma['native_block_violations']} violations of the honest block-order checker."
        )
    leader = rules["leader_receive"]
    if leader["n_orders_equal_adversarial"] == leader["n_batches"]:
        sentences.append(
            "The leader's receive order matched the adversarial preferred order on every batch."
        )
    comparable = oracle["n_batches_dbw_comparable"]
    if comparable:
        sentences.append(
            "On batches whose directed bandwidth was computed exactly "
            f"({comparable} batches), the mean excess of each rule's longest back-edge "
            "over that bandwidth is "
            + ", ".join(
                f"{RULE_LABELS[rule]} {_num(rules[rule]['mean_excess_backedge_over_dbw'])}"
                for rule in RULE_ORDER
            )
            + "."
        )
    return sentences


def _graph_sentence(graph: dict) -> str:
    mean = _num(graph["mean_exact_dbw"])
    maximum = _num(graph["max_exact_dbw"], digits=0)
    if graph["n_batches_with_nontrivial_scc"] == 0:
        acyclic = (
            " Every honest precedence graph in this condition was a DAG, "
            "so directed bandwidth is 0."
        )
    else:
        acyclic = ""
    return (
        f"Non-trivial honest SCCs appear in {graph['n_batches_with_nontrivial_scc']} "
        f"of {graph['n_batches']} batches. Largest SCC size: {graph['max_scc_size']}. "
        f"Exact directed bandwidth was computed on {graph['n_batches_exact_dbw']} batches "
        f"(mean {mean}, maximum {maximum}). "
        f"Components skipped because they exceed the brute-force cap: "
        f"{graph['n_sccs_skipped_as_too_large']}."
        + acyclic
    )


def _sensitivity_section(metrics: dict) -> list[str]:
    label = metrics["config"]["sensitivity_gamma"]
    lines = [
        f"### Same orders, checked at γ = {label}",
        "",
        "The orders are the ones produced for the primary threshold. Only the checker changes.",
        "",
        "| Condition | Rule | RO violation | Worst gap | (γ, 0) |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for condition in CONDITION_ORDER:
        sensitivity = metrics["conditions"][condition]["sensitivity"][label]
        for rule in RULE_ORDER:
            row = sensitivity[rule]
            lines.append(
                "| "
                + " | ".join(
                    [
                        CONDITION_LABELS[condition],
                        RULE_LABELS[rule],
                        _rate(row["receive_violation_rate"]),
                        _int(row["worst_gap"]),
                        "yes" if row["satisfies_bounded_0"] else "no",
                    ]
                )
                + " |"
            )
    lines.append("")
    return lines


def _extreme_sentence(rules: dict, key: str, label: str) -> str:
    pairs: list[tuple[str, float]] = []
    for rule in RULE_ORDER:
        value = rules[rule][key]
        if value is not None:
            pairs.append((rule, float(value)))
    if not pairs:
        return f"No finite {label} was recorded."
    best = min(value for _, value in pairs)
    worst = max(value for _, value in pairs)
    low = [RULE_LABELS[rule] for rule, value in pairs if abs(value - best) <= 1e-12]
    high = [RULE_LABELS[rule] for rule, value in pairs if abs(value - worst) <= 1e-12]
    rendered = _num(best) if key != "worst_gap" else _int(int(best))
    rendered_high = _num(worst) if key != "worst_gap" else _int(int(worst))
    return (
        f"Smallest {label}: {', '.join(low)} at {rendered}. "
        f"Largest {label}: {', '.join(high)} at {rendered_high}."
    )


def _rate(value: object) -> str:
    if value is None:
        return "—"
    return f"{float(value):.4f}"


def _num(value: object, digits: int = 4) -> str:
    if value is None:
        return "—"
    return f"{float(value):.{digits}f}"


def _int(value: object) -> str:
    if value is None:
        return "—"
    return str(int(value))


def _csv(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
