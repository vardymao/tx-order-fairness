"""Default experiment configuration.

The numerical parameters are part of the model, not estimates of a deployed
network. ``python -m orderfair.run`` records the values it actually used.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class SimConfig:
    """Parameters for one reproducible run.

    ``gamma_num / gamma_den`` is the fairness threshold. Block-order fairness
    in Kelkar et al. is stated for a threshold strictly above one half; the
    default 2/3 satisfies that. ``n_replicas`` is odd so that a median
    timestamp is one replica's sample rather than an average of two.
    """

    seed: int = 20261214
    n_batches: int = 400
    n_nonswap: int = 10
    n_replicas: int = 5
    n_byzantine: int = 2
    leader: int = 0
    gamma_num: int = 2
    gamma_den: int = 3
    sensitivity_gamma_num: int = 3
    sensitivity_gamma_den: int = 5
    delta_min: float = 0.02
    delta_max: float = 0.25
    react_time: float = 0.03
    back_gap: float = 1e-4
    reserve_x: float = 1000.0
    reserve_y: float = 1000.0
    fee: float = 0.003
    victim_size_min: float = 25.0
    victim_size_max: float = 80.0
    block_size: int = 4
    attack_grid: int = 161
    time_stride: float = 10.0
    batch_window: float = 1.0
    dbw_max_scc: int = 8

    def __post_init__(self) -> None:
        if self.n_batches < 1:
            raise ValueError("n_batches must be positive")
        if self.n_nonswap < 1:
            raise ValueError("n_nonswap must be positive")
        if self.n_replicas < 1 or self.n_replicas % 2 == 0:
            raise ValueError("n_replicas must be a positive odd integer")
        if not 0 <= self.n_byzantine < self.n_replicas:
            raise ValueError("n_byzantine must lie in {0, ..., n_replicas - 1}")
        if not 0 <= self.leader < self.n_replicas:
            raise ValueError("leader replica index is out of range")
        if self.leader >= self.n_byzantine:
            raise ValueError("the leader must be one of the Byzantine replicas in that condition")
        if self.gamma_den <= 0 or self.gamma_num <= 0:
            raise ValueError("gamma must be a positive fraction")
        if not (Fraction(1, 2) < self.gamma < 1):
            raise ValueError("gamma must lie strictly between 1/2 and 1")
        if not (Fraction(1, 2) < self.sensitivity_gamma < 1):
            raise ValueError("sensitivity gamma must lie strictly between 1/2 and 1")
        if not (0 <= self.delta_min < self.delta_max):
            raise ValueError("need 0 <= delta_min < delta_max")
        if self.react_time <= 0 or self.back_gap <= 0:
            raise ValueError("react_time and back_gap must be positive")
        if self.reserve_x <= 0 or self.reserve_y <= 0:
            raise ValueError("reserves must be positive")
        if not 0 <= self.fee < 1:
            raise ValueError("fee must lie in [0, 1)")
        if not 0 < self.victim_size_min < self.victim_size_max:
            raise ValueError("victim size bounds are inconsistent")
        if self.block_size < 1:
            raise ValueError("block_size must be positive")
        if self.attack_grid < 5:
            raise ValueError("attack_grid is too coarse")
        if self.dbw_max_scc < 1:
            raise ValueError("dbw_max_scc must be positive")

    @property
    def gamma(self) -> Fraction:
        return Fraction(self.gamma_num, self.gamma_den)

    @property
    def sensitivity_gamma(self) -> Fraction:
        return Fraction(self.sensitivity_gamma_num, self.sensitivity_gamma_den)

    @property
    def observe_delay(self) -> float:
        """Earliest time at which a node on the network can observe a send."""

        return self.delta_min

    def to_dict(self) -> dict[str, object]:
        return {
            "seed": self.seed,
            "n_batches": self.n_batches,
            "n_nonswap": self.n_nonswap,
            "n_replicas": self.n_replicas,
            "n_byzantine": self.n_byzantine,
            "leader": self.leader,
            "gamma": f"{self.gamma_num}/{self.gamma_den}",
            "sensitivity_gamma": (
                f"{self.sensitivity_gamma_num}/{self.sensitivity_gamma_den}"
            ),
            "delta_min": self.delta_min,
            "delta_max": self.delta_max,
            "react_time": self.react_time,
            "observe_delay": self.observe_delay,
            "back_gap": self.back_gap,
            "reserve_x": self.reserve_x,
            "reserve_y": self.reserve_y,
            "fee": self.fee,
            "victim_size_min": self.victim_size_min,
            "victim_size_max": self.victim_size_max,
            "block_size": self.block_size,
            "attack_grid": self.attack_grid,
            "time_stride": self.time_stride,
            "batch_window": self.batch_window,
            "dbw_max_scc": self.dbw_max_scc,
            "rushing_front_strictly_before_victim": self.rushing_front_before_victim(),
        }

    def rushing_front_before_victim(self) -> bool:
        """True when boundary delays put every front-run strictly before its victim.

        The front-run is sent at ``victim_send + observe_delay + react_time`` and
        then delayed by at least ``delta_min``. The victim can be delayed by at
        most ``delta_max``. The inequality is a fact about these parameters.
        """

        earliest_front = self.observe_delay + self.react_time + self.delta_min
        return earliest_front < self.delta_max

    def rushing_back_after_victim(self) -> bool:
        """True when the back-run, delayed by ``delta_max``, still follows the victim."""

        return self.observe_delay + self.react_time + self.back_gap > 0
