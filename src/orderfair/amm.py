"""Constant-product automated market maker and a contiguous sandwich.

The pool follows the Uniswap v2 reserve update: a swap of ``amount_in`` of the
input token charges ``fee``, keeps the fee inside the pool, and pays

    amount_out = reserve_out * amount_in * (1 - fee)
                 / (reserve_in + amount_in * (1 - fee)).

Profit is denominated in token X of this pool. It is not a price in any
deployed market.
"""

from __future__ import annotations

import numpy as np


class ConstantProductAMM:
    def __init__(self, reserve_x: float, reserve_y: float, fee: float) -> None:
        if reserve_x <= 0 or reserve_y <= 0:
            raise ValueError("reserves must be positive")
        if not 0 <= fee < 1:
            raise ValueError("fee must lie in [0, 1)")
        self.x = float(reserve_x)
        self.y = float(reserve_y)
        self.fee = float(fee)

    def swap_x_for_y(self, amount_in: float) -> float:
        if amount_in <= 0:
            raise ValueError("amount_in must be positive")
        dx = amount_in * (1.0 - self.fee)
        amount_out = self.y * dx / (self.x + dx)
        if not amount_out < self.y:
            raise RuntimeError("swap exhausted the output reserve")
        self.x += amount_in
        self.y -= amount_out
        return float(amount_out)

    def swap_y_for_x(self, amount_in: float) -> float:
        if amount_in <= 0:
            raise ValueError("amount_in must be positive")
        dy = amount_in * (1.0 - self.fee)
        amount_out = self.x * dy / (self.y + dy)
        if not amount_out < self.x:
            raise RuntimeError("swap exhausted the output reserve")
        self.y += amount_in
        self.x -= amount_out
        return float(amount_out)


def contiguous_sandwich_profit(
    reserve_x: float,
    reserve_y: float,
    fee: float,
    victim_in: float,
    attack_in: float,
) -> float:
    """Profit in token X of front-run, victim, back-run with nothing in between.

    The back-run sells exactly the token Y bought by the front-run.
    """

    if attack_in <= 0 or victim_in <= 0:
        raise ValueError("swap sizes must be positive")
    pool = ConstantProductAMM(reserve_x, reserve_y, fee)
    bought = pool.swap_x_for_y(attack_in)
    pool.swap_x_for_y(victim_in)
    returned = pool.swap_y_for_x(bought)
    return float(returned - attack_in)


def optimal_attack_in(
    reserve_x: float,
    reserve_y: float,
    fee: float,
    victim_in: float,
    *,
    grid: int = 161,
    cap_multiple: float = 5.0,
) -> tuple[float, float]:
    """Deterministic grid search for a contiguous sandwich size.

    Returns ``(attack_in, profit)``. A non-positive profit is returned as
    ``(0.0, best_profit)`` so the caller can skip the attack. The search
    stops at ``min(cap_multiple * victim_in, 0.5 * reserve_x)``. With a
    0.3% fee that capital cap binds: marginal profit is still positive
    there, so the returned size is the cap, not an unconstrained critical
    point and not a closed form from the sandwich-attack literature.
    """

    if victim_in <= 0:
        raise ValueError("victim_in must be positive")
    a_max = min(cap_multiple * victim_in, 0.5 * reserve_x)
    if a_max <= 0:
        return 0.0, 0.0
    coarse = np.linspace(a_max / grid, a_max, grid)
    best_a, best_p = _best_on_grid(
        coarse, reserve_x, reserve_y, fee, victim_in
    )
    span = a_max / grid
    refine_lo = max(a_max / grid, best_a - span)
    refine_hi = min(a_max, best_a + span)
    refined = np.linspace(refine_lo, refine_hi, grid)
    best_a, best_p = _best_on_grid(
        refined, reserve_x, reserve_y, fee, victim_in, floor=(best_a, best_p)
    )
    if best_p <= 1e-9:
        return 0.0, float(best_p)
    return float(best_a), float(best_p)


def _best_on_grid(
    points: np.ndarray,
    reserve_x: float,
    reserve_y: float,
    fee: float,
    victim_in: float,
    floor: tuple[float, float] | None = None,
) -> tuple[float, float]:
    best_a, best_p = (0.0, -1e300) if floor is None else floor
    for raw in points:
        attack = float(raw)
        profit = contiguous_sandwich_profit(
            reserve_x, reserve_y, fee, victim_in, attack
        )
        if profit > best_p:
            best_a, best_p = attack, profit
    return best_a, best_p
