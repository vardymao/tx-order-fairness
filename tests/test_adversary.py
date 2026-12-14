"""Adversarial timestamps, preferred order, and the rushing schedule."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orderfair.adversary import assign_byzantine_reports, preferred_order, rushing_receive_times
from orderfair.config import SimConfig
from orderfair.ordering import leader_receive, median_value
from orderfair.types import Batch, Tx


def _tx(tx_id: int, send: float, role: str) -> Tx:
    return Tx(
        tx_id=tx_id,
        role=role,
        send_time=send,
        is_swap=role in ("honest", "front") and (role == "front" or tx_id == 1),
        amount_in=10.0 if role == "front" else (20.0 if tx_id == 1 else 0.0),
        bundle_id=0 if role != "honest" or tx_id == 1 else None,
    )


def _batch() -> Batch:
    # Honest sends: tx 0 at 0.2, victim tx 1 at 0.5, tx 2 at 0.8.
    # Front tx 3 and back tx 4 are later than the victim.
    txs = (
        _tx(0, 0.2, "honest"),
        _tx(1, 0.5, "honest"),
        _tx(2, 0.8, "honest"),
        _tx(3, 0.55, "front"),
        _tx(4, 0.56, "back"),
    )
    honest_receive = {
        0: (0.30, 0.40, 0.35, 0.32, 0.38),
        1: (0.70, 0.80, 0.60, 0.75, 0.65),
        2: (0.90, 1.00, 0.95, 0.92, 0.98),
        3: (0.70, 0.72, 0.71, 0.73, 0.74),
        4: (0.80, 0.82, 0.81, 0.83, 0.84),
    }
    return Batch(
        batch_id=0,
        txs=txs,
        reported=honest_receive,
        honest_replicas=(2, 3, 4),
        byzantine_replicas=(0, 1),
        victim_id=1,
        front_id=3,
        back_id=4,
        attack_in=10.0,
        predicted_profit=1.0,
    )


class AdversaryTests(unittest.TestCase):
    def test_preferred_order_is_a_contiguous_sandwich(self) -> None:
        batch = _batch()
        order = preferred_order(batch)
        self.assertEqual(sorted(order), [0, 1, 2, 3, 4])
        victim_at = order.index(1)
        self.assertEqual(order[victim_at - 1], 3)
        self.assertEqual(order[victim_at + 1], 4)
        self.assertLess(order.index(0), victim_at)
        self.assertGreater(order.index(2), victim_at)

    def test_byzantine_leader_matches_preferred_order_and_moves_the_median(self) -> None:
        batch = _batch()
        order = preferred_order(batch)
        reported = assign_byzantine_reports(
            order,
            batch.reported,
            front_id=3,
            victim_id=1,
            back_id=4,
            byzantine=(0, 1),
            honest=(2, 3, 4),
        )
        lied = Batch(
            batch_id=0,
            txs=batch.txs,
            reported=reported,
            honest_replicas=batch.honest_replicas,
            byzantine_replicas=batch.byzantine_replicas,
            victim_id=1,
            front_id=3,
            back_id=4,
            attack_in=10.0,
            predicted_profit=1.0,
        )
        self.assertEqual(leader_receive(lied, leader=0).order, order)
        honest_front = [batch.reported[3][replica] for replica in (2, 3, 4)]
        honest_victim = [batch.reported[1][replica] for replica in (2, 3, 4)]
        self.assertAlmostEqual(
            median_value(list(reported[3])), min(honest_front)
        )
        self.assertAlmostEqual(
            median_value(list(reported[1])), max(honest_victim)
        )
        for replica in (0, 1):
            self.assertLess(reported[3][replica], min(honest_front))
            self.assertGreater(reported[1][replica], max(honest_victim))

    def test_rushing_schedule_puts_front_before_victim_before_back(self) -> None:
        config = SimConfig()
        self.assertTrue(config.rushing_front_before_victim())
        batch = _batch()
        times = rushing_receive_times(
            batch.txs,
            config,
            victim_id=1,
            front_id=3,
            back_id=4,
        )
        for replica in range(config.n_replicas):
            self.assertLess(times[3][replica], times[1][replica])
            self.assertLess(times[1][replica], times[4][replica])
            self.assertEqual(times[3][0], times[3][replica])


if __name__ == "__main__":
    unittest.main()
