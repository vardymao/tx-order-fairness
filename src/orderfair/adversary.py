"""Network delay, Byzantine receive-time reports, and the preferred order.

Three conditions share one submission skeleton.

``random_honest``. Every replica is honest. Its receive time is the send time
plus an independent uniform draw from ``[delta_min, delta_max]``.

``rushing_delay``. A network adversary pins every replica's delay inside that
same interval: the victim is delayed by ``delta_max``, the front-run by
``delta_min``, and the back-run by ``delta_max``. These times are the true
honest receive times. Checkers and ordering rules both see them. No replica
is labeled Byzantine.

``byzantine_reports``. Honest replicas keep the random delays from the first
condition. The first ``n_byzantine`` replicas, including the leader, replace
their reports by one common fake timeline that is strictly increasing in the
adversarial preferred order. When a sandwich exists, the front-run is stamped
strictly before every honest front-run sample and the victim strictly after
every honest victim sample, so with two Byzantine reports out of five the
median of the front-run equals the minimum honest sample and the median of
the victim equals the maximum honest sample.
"""

from __future__ import annotations

from orderfair.config import SimConfig
from orderfair.types import Batch, Tx


def preferred_order(batch: Batch) -> list[int]:
    """Submission order of honest transactions, with a sandwich spliced in."""

    by_id = batch.tx_map()
    victim = by_id[batch.victim_id]
    others = [
        tx
        for tx in batch.txs
        if tx.role == "honest" and tx.tx_id != batch.victim_id
    ]
    others.sort(key=lambda tx: (tx.send_time, tx.tx_id))
    bundle: list[int] = []
    if batch.front_id is not None:
        bundle.append(batch.front_id)
    bundle.append(batch.victim_id)
    if batch.back_id is not None:
        bundle.append(batch.back_id)
    ordered: list[int] = []
    placed = False
    for tx in others:
        if not placed and (tx.send_time, tx.tx_id) > (victim.send_time, victim.tx_id):
            ordered.extend(bundle)
            placed = True
        ordered.append(tx.tx_id)
    if not placed:
        ordered.extend(bundle)
    return ordered


def assign_byzantine_reports(
    preferred: list[int],
    honest_receive: dict[int, tuple[float, ...]],
    *,
    front_id: int | None,
    victim_id: int,
    back_id: int | None,
    byzantine: tuple[int, ...],
    honest: tuple[int, ...],
) -> dict[int, tuple[float, ...]]:
    """Overwrite Byzantine coordinates with one monotone fake timeline."""

    stamped = {tx_id: list(times) for tx_id, times in honest_receive.items()}
    fake = _fake_timeline(
        preferred,
        honest_receive,
        front_id=front_id,
        victim_id=victim_id,
        back_id=back_id,
        honest=honest,
    )
    for replica in byzantine:
        for tx_id, stamp in fake.items():
            stamped[tx_id][replica] = stamp
    return {tx_id: tuple(times) for tx_id, times in stamped.items()}


def _fake_timeline(
    preferred: list[int],
    honest_receive: dict[int, tuple[float, ...]],
    *,
    front_id: int | None,
    victim_id: int,
    back_id: int | None,
    honest: tuple[int, ...],
) -> dict[int, float]:
    if front_id is None or back_id is None:
        return {tx_id: -1000.0 + index for index, tx_id in enumerate(preferred)}

    front_honest = [honest_receive[front_id][replica] for replica in honest]
    victim_honest = [honest_receive[victim_id][replica] for replica in honest]
    front_stamp = min(front_honest) - 1.0
    victim_stamp = max(victim_honest) + 1.0
    back_stamp = victim_stamp + 1.0
    if not front_stamp < victim_stamp < back_stamp:
        front_stamp = min(front_stamp, victim_stamp - 2.0)
        victim_stamp = front_stamp + 1.0
        back_stamp = victim_stamp + 1.0

    front_at = preferred.index(front_id)
    bundle = [front_id, victim_id, back_id]
    if preferred[front_at : front_at + 3] != bundle:
        raise RuntimeError("preferred order did not keep the sandwich contiguous")
    prefix = preferred[:front_at]
    suffix = preferred[front_at + 3 :]
    fake: dict[int, float] = {}
    for offset, tx_id in enumerate(prefix):
        fake[tx_id] = front_stamp - (len(prefix) - offset) * 1e-3
    fake[front_id] = front_stamp
    fake[victim_id] = victim_stamp
    fake[back_id] = back_stamp
    for offset, tx_id in enumerate(suffix):
        fake[tx_id] = back_stamp + (offset + 1) * 1e-3
    return fake


def rushing_receive_times(
    txs: tuple[Tx, ...],
    config: SimConfig,
    *,
    victim_id: int,
    front_id: int | None,
    back_id: int | None,
) -> dict[int, tuple[float, ...]]:
    """Pin every replica to a boundary delay. Replicas agree exactly."""

    reported: dict[int, tuple[float, ...]] = {}
    for tx in txs:
        if tx.tx_id == victim_id:
            delay = config.delta_max
        elif front_id is not None and tx.tx_id == front_id:
            delay = config.delta_min
        elif back_id is not None and tx.tx_id == back_id:
            delay = config.delta_max
        else:
            delay = config.delta_min
        stamp = tx.send_time + delay
        reported[tx.tx_id] = tuple(stamp for _ in range(config.n_replicas))
    return reported


def replica_sets(config: SimConfig, byzantine: bool) -> tuple[tuple[int, ...], tuple[int, ...]]:
    if not byzantine:
        return tuple(range(config.n_replicas)), ()
    bad = tuple(range(config.n_byzantine))
    good = tuple(range(config.n_byzantine, config.n_replicas))
    return good, bad
