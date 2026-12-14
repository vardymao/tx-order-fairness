"""Regression checks that the measured run must satisfy.

These are properties of the checkers and the ordering rules, not claims
about a deployed network. A failure means the simulator contradicted its
own definitions.
"""

from __future__ import annotations

from orderfair.config import SimConfig


def check_invariants(metrics: dict, config: SimConfig) -> None:
    conditions = metrics["conditions"]
    for name, payload in conditions.items():
        rules = payload["rules"]
        singletons_only = payload["graph"]["n_batches_with_nontrivial_scc"] == 0
        for rule, row in rules.items():
            _same_count(
                row["fixed_block_violations"]["1"],
                row["n_receive_violations"],
                f"{name}/{rule}: block size 1 disagrees with receive-order violations",
            )
            if row["max_abs_completed_profit_error"] > 1e-6:
                raise AssertionError(
                    f"{name}/{rule}: completed sandwich profit drifted from the contiguous quote"
                )
            if row["n_attacks"] and rule == "adversarial_reorder":
                _same_count(
                    row["n_completed"],
                    row["n_attacks"],
                    f"{name}: adversarial reorder did not complete every sandwich",
                )
            if rule == "oracle_honest_batch" and row["native_block_violations"] != 0:
                raise AssertionError(
                    f"{name}: honest-oracle SCC blocks violated block-order fairness"
                )
            if rule == "oracle_honest_batch":
                _same_count(
                    row["n_orders_equal_oracle"],
                    row["n_batches"],
                    f"{name}: oracle equality counter is wrong",
                )
                if row["cross_scc_backward"] != 0:
                    raise AssertionError(
                        f"{name}: honest-oracle order reversed a cross-component precedence"
                    )
            if singletons_only and row["cross_scc_backward"] != row["n_receive_violations"]:
                raise AssertionError(
                    f"{name}/{rule}: with only singleton components, "
                    "cross-component reversals must match receive-order violations"
                )
        if name in ("random_honest", "rushing_delay"):
            gamma = rules["gamma_batch"]
            _same_count(
                gamma["n_orders_equal_oracle"],
                gamma["n_batches"],
                f"{name}: reported gamma-batch diverged from the honest oracle with no Byzantine replicas",
            )
            if gamma["native_block_violations"] != 0:
                raise AssertionError(
                    f"{name}: gamma-batch native blocks violated the honest checker"
                )
            if gamma["cross_scc_backward"] != 0:
                raise AssertionError(
                    f"{name}: gamma-batch reversed a cross-component honest precedence"
                )
        if name == "byzantine_reports":
            leader = rules["leader_receive"]
            _same_count(
                leader["n_orders_equal_adversarial"],
                leader["n_batches"],
                "byzantine leader order is not the adversarial preferred order",
            )
            if leader["n_attacks"]:
                _same_count(
                    leader["n_completed"],
                    leader["n_attacks"],
                    "byzantine leader did not complete every sandwich",
                )
        if name == "rushing_delay" and config.rushing_front_before_victim():
            for rule, row in rules.items():
                if row["n_attacks"]:
                    _same_count(
                        row["n_completed"],
                        row["n_attacks"],
                        f"rushing delay: {rule} did not complete every sandwich",
                    )


def _same_count(left: int, right: int, message: str) -> None:
    if int(left) != int(right):
        raise AssertionError(f"{message} ({left} != {right})")
