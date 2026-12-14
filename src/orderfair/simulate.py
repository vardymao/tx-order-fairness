"""Sample paired batches and execute every ordering rule.

Submissions are drawn once. Honest uniform delays are drawn once and reused
by ``random_honest`` and by the honest replicas of ``byzantine_reports``.
``rushing_delay`` replaces those delays with the boundary schedule. Ordering
rules then see only the reported timestamps of that condition, except the
adversarial reorder, which sees the submission skeleton.

Random streams come from ``numpy.random.SeedSequence`` spawned from the
configured seed: one stream for submissions and attack sizes, one stream for
honest delays. The attack-size grid is deterministic given the victim size.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from orderfair.adversary import (
    assign_byzantine_reports,
    preferred_order,
    replica_sets,
    rushing_receive_times,
)
from orderfair.amm import ConstantProductAMM, optimal_attack_in
from orderfair.config import SimConfig
from orderfair.fairness import honest_edges
from orderfair.graph import component_bandwidths
from orderfair.ordering import apply_rule
from orderfair.types import Batch, OrderResult, Tx


CONDITIONS: tuple[str, ...] = (
    "random_honest",
    "rushing_delay",
    "byzantine_reports",
)


@dataclass(frozen=True)
class Skeleton:
    batch_id: int
    txs: tuple[Tx, ...]
    honest_receive: dict[int, tuple[float, ...]]
    victim_id: int
    front_id: int | None
    back_id: int | None
    attack_in: float
    predicted_profit: float


def sample_skeletons(config: SimConfig) -> list[Skeleton]:
    sequence = np.random.SeedSequence(config.seed)
    submission_seed, delay_seed = sequence.spawn(2)
    submission_rng = np.random.default_rng(submission_seed)
    delay_rng = np.random.default_rng(delay_seed)
    skeletons: list[Skeleton] = []
    next_id = 0
    for batch_id in range(config.n_batches):
        skeleton, next_id = _one_skeleton(
            batch_id, next_id, submission_rng, delay_rng, config
        )
        skeletons.append(skeleton)
    return skeletons


def _one_skeleton(
    batch_id: int,
    next_id: int,
    submission_rng: np.random.Generator,
    delay_rng: np.random.Generator,
    config: SimConfig,
) -> tuple[Skeleton, int]:
    n_honest = config.n_nonswap + 1
    victim_slot = int(submission_rng.integers(0, n_honest))
    base = batch_id * config.time_stride
    honest_txs: list[Tx] = []
    victim_id = -1
    victim_amount = 0.0
    for slot in range(n_honest):
        offset = float(submission_rng.uniform(0.0, config.batch_window))
        send_time = base + offset
        tx_id = next_id
        next_id += 1
        if slot == victim_slot:
            log_lo = np.log(config.victim_size_min)
            log_hi = np.log(config.victim_size_max)
            victim_amount = float(np.exp(submission_rng.uniform(log_lo, log_hi)))
            victim_id = tx_id
            honest_txs.append(
                Tx(
                    tx_id=tx_id,
                    role="honest",
                    send_time=send_time,
                    is_swap=True,
                    amount_in=victim_amount,
                    bundle_id=None,
                )
            )
        else:
            honest_txs.append(
                Tx(
                    tx_id=tx_id,
                    role="honest",
                    send_time=send_time,
                    is_swap=False,
                    amount_in=0.0,
                    bundle_id=None,
                )
            )
    attack_in, predicted = optimal_attack_in(
        config.reserve_x,
        config.reserve_y,
        config.fee,
        victim_amount,
        grid=config.attack_grid,
    )
    victim_tx = next(tx for tx in honest_txs if tx.tx_id == victim_id)
    front_id: int | None = None
    back_id: int | None = None
    txs: list[Tx] = list(honest_txs)
    if attack_in > 0 and predicted > 0:
        bundle_id = batch_id
        victim_index = txs.index(victim_tx)
        txs[victim_index] = Tx(
            tx_id=victim_tx.tx_id,
            role="honest",
            send_time=victim_tx.send_time,
            is_swap=True,
            amount_in=victim_tx.amount_in,
            bundle_id=bundle_id,
        )
        front_send = victim_tx.send_time + config.observe_delay + config.react_time
        back_send = front_send + config.back_gap
        front_id = next_id
        next_id += 1
        back_id = next_id
        next_id += 1
        txs.append(
            Tx(
                tx_id=front_id,
                role="front",
                send_time=front_send,
                is_swap=True,
                amount_in=attack_in,
                bundle_id=bundle_id,
            )
        )
        txs.append(
            Tx(
                tx_id=back_id,
                role="back",
                send_time=back_send,
                is_swap=False,
                amount_in=0.0,
                bundle_id=bundle_id,
            )
        )
    honest_receive = {
        tx.tx_id: _uniform_receive(tx.send_time, delay_rng, config) for tx in txs
    }
    return (
        Skeleton(
            batch_id=batch_id,
            txs=tuple(txs),
            honest_receive=honest_receive,
            victim_id=victim_id,
            front_id=front_id,
            back_id=back_id,
            attack_in=float(attack_in if front_id is not None else 0.0),
            predicted_profit=float(predicted if front_id is not None else 0.0),
        ),
        next_id,
    )


def _uniform_receive(
    send_time: float, rng: np.random.Generator, config: SimConfig
) -> tuple[float, ...]:
    delays = rng.uniform(config.delta_min, config.delta_max, size=config.n_replicas)
    return tuple(float(send_time + delay) for delay in delays)


def materialize(skeletons: list[Skeleton], condition: str, config: SimConfig) -> list[Batch]:
    if condition not in CONDITIONS:
        raise KeyError(condition)
    batches: list[Batch] = []
    for skeleton in skeletons:
        batches.append(_materialize_one(skeleton, condition, config))
    return batches


def _materialize_one(skeleton: Skeleton, condition: str, config: SimConfig) -> Batch:
    byzantine_condition = condition == "byzantine_reports"
    honest, byzantine = replica_sets(config, byzantine_condition)
    if condition == "random_honest":
        reported = dict(skeleton.honest_receive)
    elif condition == "rushing_delay":
        reported = rushing_receive_times(
            skeleton.txs,
            config,
            victim_id=skeleton.victim_id,
            front_id=skeleton.front_id,
            back_id=skeleton.back_id,
        )
    elif condition == "byzantine_reports":
        draft = Batch(
            batch_id=skeleton.batch_id,
            txs=skeleton.txs,
            reported=skeleton.honest_receive,
            honest_replicas=honest,
            byzantine_replicas=byzantine,
            victim_id=skeleton.victim_id,
            front_id=skeleton.front_id,
            back_id=skeleton.back_id,
            attack_in=skeleton.attack_in,
            predicted_profit=skeleton.predicted_profit,
        )
        reported = assign_byzantine_reports(
            preferred_order(draft),
            skeleton.honest_receive,
            front_id=skeleton.front_id,
            victim_id=skeleton.victim_id,
            back_id=skeleton.back_id,
            byzantine=byzantine,
            honest=honest,
        )
    else:
        raise KeyError(condition)
    return Batch(
        batch_id=skeleton.batch_id,
        txs=skeleton.txs,
        reported=reported,
        honest_replicas=honest,
        byzantine_replicas=byzantine,
        victim_id=skeleton.victim_id,
        front_id=skeleton.front_id,
        back_id=skeleton.back_id,
        attack_in=skeleton.attack_in,
        predicted_profit=skeleton.predicted_profit,
    )


def order_batches(
    batches: list[Batch], rule: str, config: SimConfig
) -> list[OrderResult]:
    return [
        apply_rule(batch, rule, config.gamma, config.leader) for batch in batches
    ]


def honest_graph_summary(batch: Batch, config: SimConfig) -> dict[str, object]:
    edges = honest_edges(batch, config.gamma)
    summary = component_bandwidths(
        batch.tx_ids(), edges, max_n=config.dbw_max_scc
    )
    summary["edges"] = edges
    return summary


@dataclass
class Execution:
    completed: bool
    front_before_victim: bool
    sandwich_profit: float
    round_trip_profit: float
    round_trip_executed: bool
    victim_output: float
    victim_output_without_attack: float
    victim_loss: float
    profit_error: float


def execute_order(batch: Batch, order: list[int], config: SimConfig) -> Execution:
    """Run the constant-product pool on ``order`` and on the honest subsequence.

    Non-swap transactions do not move the pool. A back-run with no prior
    front-run reverts. Sandwich profit counts only a completed front-victim-back
    triple. Round-trip profit counts any execution of both legs, including a
    round trip that does not surround the victim.
    """

    if sorted(order) != sorted(batch.tx_ids()):
        raise ValueError("execution order is not a permutation of the batch")
    by_id = batch.tx_map()
    full = _run_pool(batch, order, by_id, config)
    honest_order = [tx_id for tx_id in order if by_id[tx_id].role == "honest"]
    honest = _run_pool(batch, honest_order, by_id, config)
    victim_loss = honest["victim_output"] - full["victim_output"]
    profit_error = 0.0
    if full["completed"] and batch.front_id is not None:
        profit_error = abs(full["sandwich_profit"] - batch.predicted_profit)
    front_before = False
    if batch.front_id is not None:
        position = {tx_id: index for index, tx_id in enumerate(order)}
        front_before = position[batch.front_id] < position[batch.victim_id]
    return Execution(
        completed=full["completed"],
        front_before_victim=front_before,
        sandwich_profit=full["sandwich_profit"],
        round_trip_profit=full["round_trip_profit"],
        round_trip_executed=full["round_trip_executed"],
        victim_output=full["victim_output"],
        victim_output_without_attack=honest["victim_output"],
        victim_loss=float(victim_loss),
        profit_error=float(profit_error),
    )


def _run_pool(
    batch: Batch,
    order: list[int],
    by_id: dict[int, Tx],
    config: SimConfig,
) -> dict[str, float | bool]:
    pool = ConstantProductAMM(config.reserve_x, config.reserve_y, config.fee)
    held_y: dict[int, float] = {}
    spent_x: dict[int, float] = {}
    round_trip: float | None = None
    victim_output = 0.0
    position = {tx_id: index for index, tx_id in enumerate(order)}
    for tx_id in order:
        tx = by_id[tx_id]
        if tx.role == "front":
            assert tx.bundle_id is not None
            bought = pool.swap_x_for_y(tx.amount_in)
            held_y[tx.bundle_id] = bought
            spent_x[tx.bundle_id] = tx.amount_in
        elif tx.role == "back":
            assert tx.bundle_id is not None
            bought = held_y.get(tx.bundle_id)
            if bought is None:
                continue
            returned = pool.swap_y_for_x(bought)
            round_trip = returned - spent_x[tx.bundle_id]
        elif tx.is_swap:
            victim_output = pool.swap_x_for_y(tx.amount_in)
    completed = False
    front_id = batch.front_id
    back_id = batch.back_id
    if (
        front_id is not None
        and back_id is not None
        and front_id in position
        and back_id in position
        and round_trip is not None
        and position[front_id] < position[batch.victim_id] < position[back_id]
    ):
        completed = True
    return {
        "completed": completed,
        "sandwich_profit": float(round_trip) if completed and round_trip is not None else 0.0,
        "round_trip_profit": float(round_trip) if round_trip is not None else 0.0,
        "round_trip_executed": round_trip is not None,
        "victim_output": float(victim_output),
    }
