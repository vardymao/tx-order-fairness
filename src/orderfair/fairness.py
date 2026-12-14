"""Checkers for the fairness predicates used in this simulation.

The literature definitions are stated for a protocol execution: every honest
node's output, warmup times, and a negligible failure probability. The
functions here inspect one total order of one simulated batch. They do not
prove that a protocol satisfies the cited definition.

Receive-order fairness, simplified from Kelkar, Zhang, Goldfeder, and Juels
(CRYPTO 2020, Definition 4.1). Let H be the honest replicas and let
``tau = ceil(gamma * |H|)``. If at least ``tau`` replicas in H received ``m``
strictly before ``m'``, write ``m ≺_γ m'``. The order violates the predicate
on that pair when ``pos(m) > pos(m')``.

Block-order fairness, simplified from the same paper (Definition 4.7, which
assumes ``gamma > 1/2``). The same premise must not lead to ``m`` being
delivered at a strictly later block index than ``m'``. Their protocols give
one delivery index to a strongly connected component of the precedence graph.
A fixed-capacity cut of a total order is a different partition; both are
reported and they are not interchangeable.

(gamma, B) gap, in the shape of Kiayias, Leonardos, and Shen
(ePrint 2023/1253, Definition 1). For every ``m ≺_γ m'`` the checker computes
``pos(m) - pos(m')``. The order meets the predicate for a bound B when every
such difference is at most B. The case B = 0 is exactly the receive-order
checker on the same pairs. Their definition lets B depend on the profile and
on directed bandwidth, and it quantifies over protocol outputs in the presence
of adversarial profiles. This checker measures the gap of one order.
"""

from __future__ import annotations

from fractions import Fraction

from orderfair.types import Batch


def threshold(gamma: Fraction, n_parties: int) -> int:
    """Smallest integer k with k >= gamma * n_parties."""

    if n_parties < 0:
        raise ValueError("n_parties must be non-negative")
    if n_parties == 0:
        return 0
    numerator = gamma.numerator * n_parties
    denominator = gamma.denominator
    return (numerator + denominator - 1) // denominator


def precedence_edges(
    reported: dict[int, tuple[float, ...]],
    tx_ids: list[int],
    replica_ids: tuple[int, ...] | list[int],
    gamma: Fraction,
) -> list[tuple[int, int]]:
    """Edges ``earlier -> later`` witnessed by at least a gamma fraction.

    Ties are not a precedence. With ``gamma > 1/2`` at most one direction of
    a pair can qualify.
    """

    replicas = list(replica_ids)
    tau = threshold(gamma, len(replicas))
    if tau <= 0:
        return []
    ordered_ids = sorted(tx_ids)
    edges: list[tuple[int, int]] = []
    for left in range(len(ordered_ids)):
        src = ordered_ids[left]
        for dst in ordered_ids[left + 1 :]:
            src_first = 0
            dst_first = 0
            for replica in replicas:
                src_time = reported[src][replica]
                dst_time = reported[dst][replica]
                if src_time < dst_time:
                    src_first += 1
                elif dst_time < src_time:
                    dst_first += 1
            if src_first >= tau:
                edges.append((src, dst))
            if dst_first >= tau:
                edges.append((dst, src))
    return edges


def honest_edges(batch: Batch, gamma: Fraction) -> list[tuple[int, int]]:
    """Precedence according to honest replicas only. Byzantine reports are ignored."""

    return precedence_edges(
        batch.reported, batch.tx_ids(), batch.honest_replicas, gamma
    )


def positions(order: list[int]) -> dict[int, int]:
    if len(order) != len(set(order)):
        raise ValueError("order contains a repeated transaction")
    return {tx_id: index for index, tx_id in enumerate(order)}


def pair_gaps(order: list[int], edges: list[tuple[int, int]]) -> list[int]:
    """``pos(src) - pos(dst)`` for each precedence edge src -> dst.

    A positive gap is a receive-order violation of that length. A negative gap
    means the preferred transaction is already ahead.
    """

    pos = positions(order)
    return [pos[src] - pos[dst] for src, dst in edges]


def receive_violations(gaps: list[int]) -> int:
    return sum(1 for gap in gaps if gap > 0)


def block_index_fixed(order: list[int], block_size: int) -> dict[int, int]:
    if block_size < 1:
        raise ValueError("block_size must be positive")
    return {tx_id: index // block_size for index, tx_id in enumerate(order)}


def block_violations(block_of: dict[int, int], edges: list[tuple[int, int]]) -> int:
    """Count edges whose preferred-earlier transaction is in a later block."""

    return sum(1 for src, dst in edges if block_of[src] > block_of[dst])


def satisfies_bound(gaps: list[int], bound: int) -> bool:
    """(gamma, B) holds vacuously when ``gaps`` is empty."""

    return all(gap <= bound for gap in gaps)


def worst_gap(gaps: list[int]) -> int | None:
    if not gaps:
        return None
    return max(gaps)


def send_order_inversions(
    send_time: dict[int, float], order: list[int], tx_ids: list[int] | None = None
) -> tuple[int, int]:
    """Pairs whose later submission is placed before the earlier submission.

    ``send_time`` is the submission clock, not a receive clock. Ties break by
    transaction id. This is not a receive-order-fairness violation.
    """

    chosen = list(order if tx_ids is None else [tx_id for tx_id in order if tx_id in set(tx_ids)])
    inversions = 0
    total = 0
    for earlier_index in range(len(chosen)):
        left = chosen[earlier_index]
        for right in chosen[earlier_index + 1 :]:
            total += 1
            left_key = (send_time[left], left)
            right_key = (send_time[right], right)
            if left_key > right_key:
                inversions += 1
    return inversions, total
