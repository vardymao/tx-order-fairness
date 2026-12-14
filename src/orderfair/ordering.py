"""Ordering rules.

Four of the rules are functions of reported timestamps. The fifth ignores
timestamps and emits the adversarial party's preferred order. None of them is
Aequitas, Themis, or Taxis.

``gamma_batch`` builds the gamma-precedence graph on the timestamps it is
allowed to see, contracts strongly connected components, emits each component
as one block in topological order, and orders transactions inside a component
by median timestamp. On a DAG this is a linear extension, so the receive-order
checker on that same graph accepts it. On a cyclic component some internal
edge is a back edge in every total order; the rule still gives the whole
component one block index, which is the relaxation in block-order fairness.
The tie break, the median sort inside a component, and the decision to trust
every replica's report are choices of this simulator.
"""

from __future__ import annotations

from fractions import Fraction

from orderfair.fairness import precedence_edges
from orderfair.graph import strongly_connected_components, topological_components
from orderfair.types import Batch, OrderResult


RULES: tuple[str, ...] = (
    "leader_receive",
    "median_timestamp",
    "gamma_batch",
    "oracle_honest_batch",
    "adversarial_reorder",
)


def median_value(samples: list[float]) -> float:
    if not samples:
        raise ValueError("median of an empty sample")
    ordered = sorted(samples)
    return ordered[len(ordered) // 2]


def _median_key(batch: Batch, tx_id: int, replicas: tuple[int, ...] | list[int]) -> tuple[float, int]:
    samples = [batch.reported[tx_id][replica] for replica in replicas]
    return (median_value(samples), tx_id)


def leader_receive(batch: Batch, leader: int) -> OrderResult:
    """First-seen order at a single replica."""

    order = sorted(
        batch.tx_ids(),
        key=lambda tx_id: (batch.reported[tx_id][leader], tx_id),
    )
    return OrderResult(order=order, native_blocks=None, rule="leader_receive")


def median_timestamp(batch: Batch, replicas: list[int] | None = None) -> OrderResult:
    """Sort by the median reported receive time.

    By default every replica is included, Byzantine reports included. Pass
    ``replicas`` to restrict the sample.
    """

    if replicas is None:
        width = len(next(iter(batch.reported.values())))
        used = list(range(width))
    else:
        used = list(replicas)
    order = sorted(batch.tx_ids(), key=lambda tx_id: _median_key(batch, tx_id, used))
    return OrderResult(order=order, native_blocks=None, rule="median_timestamp")


def gamma_batch(
    batch: Batch,
    replicas: tuple[int, ...] | list[int],
    gamma: Fraction,
    *,
    rule_name: str,
) -> OrderResult:
    """SCC batch order on ``replicas`` at threshold ``gamma``.

    Each SCC is one native block. The block index is the rank of that SCC in
    the condensation, not a fixed capacity.
    """

    tx_ids = batch.tx_ids()
    edges = precedence_edges(batch.reported, tx_ids, replicas, gamma)
    components = strongly_connected_components(tx_ids, edges)

    def component_key(component: list[int]) -> tuple[float, int]:
        medians = [_median_key(batch, tx_id, replicas)[0] for tx_id in component]
        return (median_value(medians), min(component))

    ordered_components = topological_components(components, edges, component_key)
    order: list[int] = []
    blocks: dict[int, int] = {}
    for rank, component in enumerate(ordered_components):
        internal = sorted(component, key=lambda tx_id: _median_key(batch, tx_id, replicas))
        for tx_id in internal:
            blocks[tx_id] = rank
            order.append(tx_id)
    return OrderResult(order=order, native_blocks=blocks, rule=rule_name)


def reported_gamma_batch(batch: Batch, gamma: Fraction) -> OrderResult:
    """Gamma-batch using every replica's report, including Byzantine lies."""

    width = len(next(iter(batch.reported.values())))
    return gamma_batch(
        batch, list(range(width)), gamma, rule_name="gamma_batch"
    )


def oracle_honest_batch(batch: Batch, gamma: Fraction) -> OrderResult:
    """Gamma-batch on honest receive times.

    This is an oracle baseline. A protocol that does not know the honest set
    cannot run it. It is included so the Byzantine condition has a benchmark
    that is not fooled by lying timestamps.
    """

    return gamma_batch(
        batch,
        batch.honest_replicas,
        gamma,
        rule_name="oracle_honest_batch",
    )


def adversarial_reorder(batch: Batch) -> OrderResult:
    """The ordering party's preferred permutation.

    Honest transactions stay in submission order. If a sandwich was submitted,
    its front-run is placed immediately before the victim and its back-run
    immediately after the victim. Timestamps are ignored.
    """

    from orderfair.adversary import preferred_order

    return OrderResult(
        order=preferred_order(batch),
        native_blocks=None,
        rule="adversarial_reorder",
    )


def apply_rule(batch: Batch, rule: str, gamma: Fraction, leader: int) -> OrderResult:
    if rule == "leader_receive":
        return leader_receive(batch, leader)
    if rule == "median_timestamp":
        return median_timestamp(batch)
    if rule == "gamma_batch":
        return reported_gamma_batch(batch, gamma)
    if rule == "oracle_honest_batch":
        return oracle_honest_batch(batch, gamma)
    if rule == "adversarial_reorder":
        return adversarial_reorder(batch)
    raise KeyError(f"unknown ordering rule {rule}")
