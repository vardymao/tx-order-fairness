"""Aggregate checkers and sandwich execution into experiment tables."""

from __future__ import annotations

import math
from fractions import Fraction

import numpy as np

from orderfair.config import SimConfig
from orderfair.fairness import (
    block_index_fixed,
    block_violations,
    honest_edges,
    pair_gaps,
    positions,
    receive_violations,
    satisfies_bound,
    send_order_inversions,
    worst_gap,
)
from orderfair.graph import topological_components
from orderfair.ordering import RULES, median_value
from orderfair.simulate import execute_order, honest_graph_summary
from orderfair.types import Batch, OrderResult

BOUNDS: tuple[int, ...] = (0, 1, 2, 4, 8)


def evaluate_condition(
    batches: list[Batch],
    orders: dict[str, list[OrderResult]],
    config: SimConfig,
) -> dict[str, object]:
    prepared = [_prepare_batch(batch, config) for batch in batches]
    oracle_orders = orders["oracle_honest_batch"]
    adversarial_orders = orders["adversarial_reorder"]
    rule_stats = {
        rule: _evaluate_rule(
            batches,
            orders[rule],
            oracle_orders,
            adversarial_orders,
            prepared,
            config,
        )
        for rule in RULES
    }
    return {
        "graph": _graph_totals(prepared),
        "rules": rule_stats,
        "sensitivity": {
            f"{config.sensitivity_gamma_num}/{config.sensitivity_gamma_den}": {
                rule: _sensitivity_rule(
                    batches, orders[rule], config.sensitivity_gamma
                )
                for rule in RULES
            }
        },
    }


def _prepare_batch(batch: Batch, config: SimConfig) -> dict[str, object]:
    summary = honest_graph_summary(batch, config)
    edges: list[tuple[int, int]] = summary["edges"]  # type: ignore[assignment]
    components = summary["components"]
    scc_blocks = _scc_block_index(batch, components, edges)
    send_time = {tx.tx_id: tx.send_time for tx in batch.txs}
    honest_ids = [tx.tx_id for tx in batch.txs if tx.role == "honest"]
    return {
        "edges": edges,
        "scc_blocks": scc_blocks,
        "graph_exact": summary["graph_exact"],
        "n_skipped": summary["n_skipped"],
        "n_nontrivial": summary["n_nontrivial"],
        "max_scc_size": summary["max_scc_size"],
        "send_time": send_time,
        "honest_ids": honest_ids,
    }


def _scc_block_index(
    batch: Batch,
    components: list[list[int]],
    edges: list[tuple[int, int]],
) -> dict[int, int]:
    """Block index = condensation rank of the honest precedence graph.

    The tie break matches the oracle rule's component key, so the oracle's
    native blocks and this partition agree up to components that the median
    key orders differently only when keys tie. Ranks follow the same key.
    """

    replicas = batch.honest_replicas

    def component_key(component: list[int]) -> tuple[float, int]:
        medians = [
            median_value([batch.reported[tx_id][replica] for replica in replicas])
            for tx_id in component
        ]
        return (median_value(medians), min(component))

    ordered = topological_components(components, edges, component_key)
    blocks: dict[int, int] = {}
    for rank, component in enumerate(ordered):
        for tx_id in component:
            blocks[tx_id] = rank
    return blocks


def _evaluate_rule(
    batches: list[Batch],
    results: list[OrderResult],
    oracle: list[OrderResult],
    adversarial: list[OrderResult],
    prepared: list[dict[str, object]],
    config: SimConfig,
) -> dict[str, object]:
    gaps_all: list[int] = []
    batch_receive_rates: list[float] = []
    batch_profit: list[float] = []
    batch_loss: list[float] = []
    batch_completion: list[float] = []
    fixed_sizes = list(dict.fromkeys((1, config.block_size)))
    fixed_counts = {size: 0 for size in fixed_sizes}
    fixed_edges = 0
    scc_block_viol = 0
    cross_edge_total = 0
    native_viol = 0
    native_edges = 0
    has_native = results[0].native_blocks is not None if results else False
    n_completed = 0
    n_attacks = 0
    n_front_before = 0
    sandwich_profit = 0.0
    round_trip_profit = 0.0
    max_profit_error = 0.0
    honest_inv = 0
    honest_pairs = 0
    all_inv = 0
    all_pairs = 0
    equal_oracle = 0
    equal_adversarial = 0
    excess: list[float] = []

    for batch, result, oracle_result, adversarial_result, info in zip(
        batches, results, oracle, adversarial, prepared
    ):
        edges: list[tuple[int, int]] = info["edges"]  # type: ignore[assignment]
        gaps = pair_gaps(result.order, edges)
        gaps_all.extend(gaps)
        if edges:
            batch_receive_rates.append(receive_violations(gaps) / len(edges))
        for size in fixed_counts:
            fixed_counts[size] += block_violations(
                block_index_fixed(result.order, size), edges
            )
        fixed_edges += len(edges)
        cross_back, cross_edges = _cross_component_back_edges(
            result.order, edges, info["scc_blocks"]  # type: ignore[arg-type]
        )
        scc_block_viol += cross_back
        cross_edge_total += cross_edges
        if result.native_blocks is not None:
            native_viol += block_violations(result.native_blocks, edges)
            native_edges += len(edges)
        execution = execute_order(batch, result.order, config)
        batch_profit.append(execution.sandwich_profit)
        batch_loss.append(execution.victim_loss)
        sandwich_profit += execution.sandwich_profit
        round_trip_profit += execution.round_trip_profit
        max_profit_error = max(max_profit_error, execution.profit_error)
        if batch.front_id is not None:
            n_attacks += 1
            batch_completion.append(1.0 if execution.completed else 0.0)
            n_completed += int(execution.completed)
            n_front_before += int(execution.front_before_victim)
        send_time: dict[int, float] = info["send_time"]  # type: ignore[assignment]
        inv, total = send_order_inversions(send_time, result.order, info["honest_ids"])  # type: ignore[arg-type]
        honest_inv += inv
        honest_pairs += total
        inv, total = send_order_inversions(send_time, result.order)
        all_inv += inv
        all_pairs += total
        if result.order == oracle_result.order:
            equal_oracle += 1
        if result.order == adversarial_result.order:
            equal_adversarial += 1
        dbw = info["graph_exact"]
        if edges and dbw is not None:
            rule_back = max(0, max(gaps))
            excess.append(float(rule_back) - float(dbw))

    n_edges = len(gaps_all)
    n_receive = receive_violations(gaps_all)
    worst = worst_gap(gaps_all)
    positive = [gap for gap in gaps_all if gap > 0]
    receive_mean, receive_se = _mean_se(batch_receive_rates)
    profit_mean, profit_se = _mean_se(batch_profit)
    loss_mean, loss_se = _mean_se(batch_loss)
    completion_mean, completion_se = _mean_se(batch_completion)
    pooled_completion = (n_completed / n_attacks) if n_attacks else None
    return {
        "n_batches": len(batches),
        "n_attacks": n_attacks,
        "n_receive_edges": n_edges,
        "n_receive_violations": n_receive,
        "receive_violation_rate": _div(n_receive, n_edges),
        "receive_violation_batch_mean": receive_mean,
        "receive_violation_rate_se": receive_se,
        "worst_gap": worst,
        "mean_positive_gap": (float(np.mean(positive)) if positive else None),
        "n_positive_gaps": len(positive),
        "fraction_gap_leq": {
            str(bound): _div(sum(1 for gap in gaps_all if gap <= bound), n_edges)
            for bound in BOUNDS
        },
        "satisfies_bounded": {
            str(bound): bool(satisfies_bound(gaps_all, bound)) for bound in BOUNDS
        },
        "fixed_block_violations": {str(size): count for size, count in fixed_counts.items()},
        "fixed_block_violation_rate": {
            str(size): _div(count, fixed_edges) for size, count in fixed_counts.items()
        },
        "cross_scc_backward": scc_block_viol,
        "cross_scc_edges": cross_edge_total,
        "cross_scc_backward_rate": _div(scc_block_viol, cross_edge_total),
        "native_block_violations": native_viol if has_native else None,
        "native_block_violation_rate": _div(native_viol, native_edges) if has_native else None,
        "n_completed": n_completed,
        "completion_rate": pooled_completion,
        "completion_batch_mean": completion_mean,
        "completion_rate_se": completion_se,
        "n_front_before_victim": n_front_before,
        "front_before_victim_rate": _div(n_front_before, n_attacks),
        "total_sandwich_profit_token_x": sandwich_profit,
        "mean_profit_per_batch_token_x": profit_mean,
        "mean_profit_per_batch_se": profit_se,
        "mean_profit_per_completed_token_x": (
            sandwich_profit / n_completed if n_completed else None
        ),
        "total_round_trip_profit_token_x": round_trip_profit,
        "mean_victim_output_loss_token_y": loss_mean,
        "mean_victim_output_loss_se": loss_se,
        "max_abs_completed_profit_error": max_profit_error,
        "honest_send_inversions": honest_inv,
        "honest_send_pairs": honest_pairs,
        "honest_send_inversion_rate": _div(honest_inv, honest_pairs),
        "all_send_inversions": all_inv,
        "all_send_pairs": all_pairs,
        "all_send_inversion_rate": _div(all_inv, all_pairs),
        "n_orders_equal_oracle": equal_oracle,
        "n_orders_equal_adversarial": equal_adversarial,
        "mean_excess_backedge_over_dbw": _mean_se(excess)[0] if excess else None,
        "max_excess_backedge_over_dbw": max(excess) if excess else None,
        "n_batches_dbw_comparable": len(excess),
    }


def _cross_component_back_edges(
    order: list[int],
    edges: list[tuple[int, int]],
    block_of: dict[int, int],
) -> tuple[int, int]:
    """Precedence edges that leave their component and are placed backward.

    Pairs inside one strongly connected component are not counted. Block-order
    fairness allows any order inside the component. When every component is a
    singleton, the count equals the receive-order violation count.
    """

    pos = positions(order)
    backward = 0
    cross = 0
    for src, dst in edges:
        if block_of[src] == block_of[dst]:
            continue
        cross += 1
        if pos[src] > pos[dst]:
            backward += 1
    return backward, cross


def _sensitivity_rule(
    batches: list[Batch], results: list[OrderResult], gamma: Fraction
) -> dict[str, object]:
    gaps_all: list[int] = []
    for batch, result in zip(batches, results):
        edges = honest_edges(batch, gamma)
        gaps_all.extend(pair_gaps(result.order, edges))
    n_edges = len(gaps_all)
    n_receive = receive_violations(gaps_all)
    return {
        "n_receive_edges": n_edges,
        "n_receive_violations": n_receive,
        "receive_violation_rate": _div(n_receive, n_edges),
        "worst_gap": worst_gap(gaps_all),
        "satisfies_bounded_0": bool(satisfies_bound(gaps_all, 0)),
    }


def _graph_totals(prepared: list[dict[str, object]]) -> dict[str, object]:
    skipped = 0
    nontrivial = 0
    max_scc = 0
    exact: list[float] = []
    n_exact_batches = 0
    for info in prepared:
        skipped += int(info["n_skipped"])  # type: ignore[arg-type]
        if int(info["n_nontrivial"]):  # type: ignore[arg-type]
            nontrivial += 1
        max_scc = max(max_scc, int(info["max_scc_size"]))  # type: ignore[arg-type]
        if info["graph_exact"] is not None:
            n_exact_batches += 1
            exact.append(float(info["graph_exact"]))  # type: ignore[arg-type]
    return {
        "n_batches": len(prepared),
        "n_batches_with_nontrivial_scc": nontrivial,
        "max_scc_size": max_scc,
        "n_sccs_skipped_as_too_large": skipped,
        "n_batches_exact_dbw": n_exact_batches,
        "mean_exact_dbw": float(np.mean(exact)) if exact else None,
        "max_exact_dbw": max(exact) if exact else None,
    }


def _div(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return float(numerator) / float(denominator)


def _mean_se(values: list[float]) -> tuple[float | None, float | None]:
    if not values:
        return None, None
    array = np.asarray(values, dtype=float)
    mean = float(array.mean())
    if len(array) < 2:
        return mean, None
    se = float(array.std(ddof=1) / math.sqrt(len(array)))
    return mean, se
