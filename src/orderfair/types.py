"""Transactions and one ordering batch."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Tx:
    """One transaction inside a batch.

    ``role`` is ``honest``, ``front``, or ``back``. A back-run sells, at
    execution time, whatever token Y the paired front-run bought. Its
    ``amount_in`` is unused.
    """

    tx_id: int
    role: str
    send_time: float
    is_swap: bool
    amount_in: float
    bundle_id: int | None


@dataclass(frozen=True)
class Batch:
    """A closed set of transactions together with reported receive times.

    ``reported[tx_id][replica]`` is the receive timestamp that replica
    contributes. Honest replicas report their true receive time. Byzantine
    replicas may report a lie. ``honest_replicas`` is the only set the
    fairness checkers consult.
    """

    batch_id: int
    txs: tuple[Tx, ...]
    reported: dict[int, tuple[float, ...]]
    honest_replicas: tuple[int, ...]
    byzantine_replicas: tuple[int, ...]
    victim_id: int
    front_id: int | None
    back_id: int | None
    attack_in: float
    predicted_profit: float

    def tx_map(self) -> dict[int, Tx]:
        return {tx.tx_id: tx for tx in self.txs}

    def tx_ids(self) -> list[int]:
        return [tx.tx_id for tx in self.txs]


@dataclass(frozen=True)
class OrderResult:
    """A total order and, when the rule defines blocks, a block index per tx."""

    order: list[int]
    native_blocks: dict[int, int] | None
    rule: str
