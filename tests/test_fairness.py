"""Precedence checkers, components, and directed bandwidth."""

from __future__ import annotations

import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orderfair.fairness import (
    block_index_fixed,
    block_violations,
    honest_edges,
    pair_gaps,
    precedence_edges,
    receive_violations,
    satisfies_bound,
    threshold,
)
from orderfair.graph import directed_bandwidth, strongly_connected_components
from orderfair.ordering import gamma_batch
from orderfair.types import Batch, Tx


GAMMA = Fraction(2, 3)


def _tx(tx_id: int, send: float, role: str = "honest") -> Tx:
    return Tx(
        tx_id=tx_id,
        role=role,
        send_time=send,
        is_swap=role in ("honest", "front") and tx_id == 0 or role == "front",
        amount_in=1.0 if role != "back" else 0.0,
        bundle_id=None,
    )


def _batch(times: dict[int, tuple[float, ...]], honest: tuple[int, ...]) -> Batch:
    txs = tuple(_tx(tx_id, float(tx_id)) for tx_id in sorted(times))
    return Batch(
        batch_id=0,
        txs=txs,
        reported=times,
        honest_replicas=honest,
        byzantine_replicas=tuple(r for r in range(len(next(iter(times.values())))) if r not in honest),
        victim_id=min(times),
        front_id=None,
        back_id=None,
        attack_in=0.0,
        predicted_profit=0.0,
    )


class ThresholdTests(unittest.TestCase):
    def test_ceil_of_gamma_times_n(self) -> None:
        self.assertEqual(threshold(Fraction(2, 3), 5), 4)
        self.assertEqual(threshold(Fraction(2, 3), 3), 2)
        self.assertEqual(threshold(Fraction(3, 5), 5), 3)
        self.assertEqual(threshold(Fraction(1, 1), 5), 5)


class CycleTests(unittest.TestCase):
    def setUp(self) -> None:
        # Three replicas, the Condorcet cycle used by Kelkar et al.
        # Replica 0: 0 before 1 before 2
        # Replica 1: 1 before 2 before 0
        # Replica 2: 2 before 0 before 1
        self.times = {
            0: (1.0, 3.0, 2.0),
            1: (2.0, 1.0, 3.0),
            2: (3.0, 2.0, 1.0),
        }
        self.batch = _batch(self.times, honest=(0, 1, 2))
        self.edges = precedence_edges(self.times, [0, 1, 2], (0, 1, 2), GAMMA)

    def test_cycle_edges_and_bandwidth(self) -> None:
        self.assertEqual(sorted(self.edges), [(0, 1), (1, 2), (2, 0)])
        components = strongly_connected_components([0, 1, 2], self.edges)
        self.assertEqual(len(components), 1)
        # The wrap-around order 0,1,2 has a back edge of length 2. The order
        # 0,2,1 has only adjacent back edges, so the bandwidth is 1.
        self.assertEqual(directed_bandwidth([0, 1, 2], self.edges), 1)

    def test_gamma_batch_puts_the_cycle_in_one_block(self) -> None:
        result = gamma_batch(self.batch, (0, 1, 2), GAMMA, rule_name="gamma_batch")
        self.assertEqual(len(set(result.native_blocks.values())), 1)
        self.assertEqual(block_violations(result.native_blocks, self.edges), 0)
        gaps = pair_gaps(result.order, self.edges)
        self.assertEqual(receive_violations(gaps), 1)
        self.assertEqual(max(gaps), 2)
        self.assertGreater(max(gaps), directed_bandwidth([0, 1, 2], self.edges))
        self.assertFalse(satisfies_bound(gaps, 0))
        self.assertTrue(satisfies_bound(gaps, 2))

    def test_block_size_one_matches_receive_order(self) -> None:
        order = [2, 0, 1]
        gaps = pair_gaps(order, self.edges)
        blocks = block_index_fixed(order, 1)
        self.assertEqual(block_violations(blocks, self.edges), receive_violations(gaps))


class DagTests(unittest.TestCase):
    def test_agreed_order_has_no_violation_and_zero_bandwidth(self) -> None:
        times = {
            0: (1.0, 1.1, 1.2),
            1: (2.0, 2.1, 2.2),
            2: (3.0, 3.1, 3.2),
        }
        batch = _batch(times, honest=(0, 1, 2))
        edges = honest_edges(batch, GAMMA)
        self.assertEqual(edges, [(0, 1), (0, 2), (1, 2)])
        self.assertEqual(directed_bandwidth([0, 1, 2], edges), 0)
        result = gamma_batch(batch, (0, 1, 2), GAMMA, rule_name="oracle_honest_batch")
        self.assertEqual(result.order, [0, 1, 2])
        self.assertEqual(receive_violations(pair_gaps(result.order, edges)), 0)
        self.assertEqual(block_violations(result.native_blocks, edges), 0)

    def test_checker_ignores_byzantine_coordinates(self) -> None:
        times = {
            0: (1.0, 5.0, 1.0),
            1: (2.0, 0.0, 2.0),
        }
        batch = _batch(times, honest=(0, 2))
        edges = honest_edges(batch, GAMMA)
        lied = {
            0: (1.0, -100.0, 1.0),
            1: (2.0, 100.0, 2.0),
        }
        lied_batch = _batch(lied, honest=(0, 2))
        self.assertEqual(edges, honest_edges(lied_batch, GAMMA))
        self.assertEqual(edges, [(0, 1)])


if __name__ == "__main__":
    unittest.main()
