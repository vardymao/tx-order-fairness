"""Precedence graphs: strongly connected components and directed bandwidth.

Directed bandwidth is the quantity in Kiayias, Leonardos, and Shen
(ePrint 2023/1253, Definition 3): over linear orders, minimize the longest
back-edge. An edge ``u -> v`` means ``u`` should precede ``v``. It is a back
edge of an order when the position of ``u`` is greater than the position of
``v``, and its length is that difference.

This module computes the value exactly on components of size at most
``max_n`` by searching permutations. It does not implement the Taxis protocol,
and it does not approximate the NP-hard problem on larger components.
"""

from __future__ import annotations

import itertools


def strongly_connected_components(
    nodes: list[int], edges: list[tuple[int, int]]
) -> list[list[int]]:
    """Tarjan's algorithm. Each component is returned sorted by node id."""

    adj: dict[int, list[int]] = {node: [] for node in nodes}
    for src, dst in edges:
        if src not in adj or dst not in adj:
            raise KeyError("edge endpoint is not in the node set")
        if src != dst:
            adj[src].append(dst)
    for node in adj:
        adj[node].sort()

    index = 0
    stack: list[int] = []
    onstack: set[int] = set()
    indices: dict[int, int] = {}
    lowlink: dict[int, int] = {}
    components: list[list[int]] = []

    def strongconnect(node: int) -> None:
        nonlocal index
        indices[node] = index
        lowlink[node] = index
        index += 1
        stack.append(node)
        onstack.add(node)
        for nxt in adj[node]:
            if nxt not in indices:
                strongconnect(nxt)
                lowlink[node] = min(lowlink[node], lowlink[nxt])
            elif nxt in onstack:
                lowlink[node] = min(lowlink[node], indices[nxt])
        if lowlink[node] == indices[node]:
            component: list[int] = []
            while True:
                popped = stack.pop()
                onstack.remove(popped)
                component.append(popped)
                if popped == node:
                    break
            component.sort()
            components.append(component)

    for node in sorted(nodes):
        if node not in indices:
            strongconnect(node)
    return components


def topological_components(
    components: list[list[int]],
    edges: list[tuple[int, int]],
    key,
) -> list[list[int]]:
    """Kahn order of the condensation. ``key`` breaks ties deterministically.

    ``key`` receives a component and must return a totally ordered value.
    Smaller keys are emitted first.
    """

    locate: dict[int, int] = {}
    for comp_index, component in enumerate(components):
        for node in component:
            locate[node] = comp_index
    count = len(components)
    outgoing: list[set[int]] = [set() for _ in range(count)]
    indegree = [0] * count
    for src, dst in edges:
        src_c = locate[src]
        dst_c = locate[dst]
        if src_c != dst_c and dst_c not in outgoing[src_c]:
            outgoing[src_c].add(dst_c)
            indegree[dst_c] += 1

    def sort_key(comp_index: int) -> tuple:
        return (key(components[comp_index]), comp_index)

    ready = [i for i in range(count) if indegree[i] == 0]
    ready.sort(key=sort_key)
    ordered: list[list[int]] = []
    while ready:
        current = ready.pop(0)
        ordered.append(components[current])
        for nxt in sorted(outgoing[current]):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
        ready.sort(key=sort_key)
    if len(ordered) != count:
        raise RuntimeError("condensation of an SCC partition was cyclic")
    return ordered


def directed_bandwidth(
    nodes: list[int], edges: list[tuple[int, int]], *, max_n: int = 8
) -> int | None:
    """Exact directed bandwidth, or ``None`` if the component is too large.

    ``None`` means the value was not computed. It is not a bandwidth of zero.
    A DAG on these nodes returns 0.
    """

    uniq = sorted(set(nodes))
    size = len(uniq)
    if size <= 1:
        return 0
    node_set = set(uniq)
    internal = [
        (src, dst)
        for src, dst in edges
        if src in node_set and dst in node_set and src != dst
    ]
    if not internal:
        return 0
    if size > max_n:
        return None
    best = size - 1
    for perm in itertools.permutations(uniq):
        position = {node: index for index, node in enumerate(perm)}
        gap = 0
        pruned = False
        for src, dst in internal:
            length = position[src] - position[dst]
            if length > gap:
                gap = length
                if gap >= best:
                    pruned = True
                    break
        if not pruned and gap < best:
            best = gap
            if best == 0:
                return 0
    return best


def component_bandwidths(
    nodes: list[int],
    edges: list[tuple[int, int]],
    *,
    max_n: int = 8,
) -> dict[str, object]:
    """Bandwidth summary of every SCC.

    ``max_exact`` is the maximum exact bandwidth among components that were
    fully computed, or ``None`` when every non-trivial component was skipped.
    ``graph_exact`` is that same maximum when every component was computed,
    which is the directed bandwidth of the whole graph (the max over SCCs).
    """

    components = strongly_connected_components(nodes, edges)
    nontrivial = [component for component in components if len(component) > 1]
    exact_values: list[int] = []
    skipped = 0
    max_size = max((len(component) for component in components), default=0)
    all_exact = True
    for component in components:
        value = directed_bandwidth(component, edges, max_n=max_n)
        if value is None:
            all_exact = False
            skipped += 1
        else:
            exact_values.append(value)
    return {
        "n_components": len(components),
        "n_nontrivial": len(nontrivial),
        "max_scc_size": max_size,
        "n_skipped": skipped,
        "max_exact": max(exact_values) if exact_values else None,
        "graph_exact": max(exact_values) if all_exact and exact_values else None,
        "components": components,
    }
