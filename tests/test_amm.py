"""Pool arithmetic and the capital-capped sandwich grid."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orderfair.amm import ConstantProductAMM, contiguous_sandwich_profit, optimal_attack_in


class AmmTests(unittest.TestCase):
    def test_zero_fee_matches_the_constant_product_identity(self) -> None:
        pool = ConstantProductAMM(100.0, 100.0, 0.0)
        out = pool.swap_x_for_y(10.0)
        self.assertAlmostEqual(out, 100.0 * 10.0 / 110.0)
        self.assertAlmostEqual(pool.x, 110.0)
        self.assertAlmostEqual(pool.y * pool.x, 100.0 * 100.0)

    def test_fee_is_retained_in_the_pool(self) -> None:
        pool = ConstantProductAMM(100.0, 100.0, 0.003)
        before = pool.x * pool.y
        pool.swap_x_for_y(10.0)
        self.assertGreater(pool.x * pool.y, before)
        self.assertAlmostEqual(pool.x, 110.0)

    def test_contiguous_profit_is_zero_only_when_the_round_trip_is_flat(self) -> None:
        profit = contiguous_sandwich_profit(1000.0, 1000.0, 0.003, 25.0, 50.0)
        self.assertGreater(profit, 0.0)

    def test_default_victim_size_is_worth_attacking_under_the_cap(self) -> None:
        attack, profit = optimal_attack_in(1000.0, 1000.0, 0.003, 25.0, grid=161)
        self.assertGreater(attack, 0.0)
        self.assertGreater(profit, 0.0)
        self.assertAlmostEqual(attack, 5.0 * 25.0)

    def test_grid_is_deterministic(self) -> None:
        first = optimal_attack_in(1000.0, 1000.0, 0.003, 40.0, grid=81)
        second = optimal_attack_in(1000.0, 1000.0, 0.003, 40.0, grid=81)
        self.assertEqual(first, second)

    def test_rejects_non_positive_input(self) -> None:
        pool = ConstantProductAMM(10.0, 10.0, 0.0)
        with self.assertRaises(ValueError):
            pool.swap_x_for_y(0.0)


if __name__ == "__main__":
    unittest.main()
