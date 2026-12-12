from collections import deque
import numpy as np

from world import make_nodes, find_neighbours
from routing import compute_hops, choose_main_parents
from backup import choose_backup_parents
from sim import run_simulation, random_fail, stretch_fail
from step6 import run_with_backups

GW0, GW1 = 0, 99          # booth at the start of the road, second booth at the end


def parents_toward(source, neighbours, positions):
    """Hop counts from 'source', and for each node a parent one hop closer to it."""
    hops = {source: 0}
    queue = deque([source])
    while queue:
        u = queue.popleft()
        for v in neighbours[u]:
            if v not in hops:
                hops[v] = hops[u] + 1
                queue.append(v)
    par = {}
    for node, h in hops.items():
        if node == source:
            continue
        cands = [nb for nb in neighbours[node] if hops.get(nb) == h - 1]
        par[node] = min(cands, key=lambda nb: abs(positions[nb, 0] - positions[source, 0]))
    return hops, par


def send_two_gateways(src, par, near, alive):
    """Head for the nearer booth. If the next node is dead, switch ONCE to the other booth."""
    node, g, switched, steps = src, near[src], False, 0
    while node not in (GW0, GW1):
        if not alive[node]:
            return False
        nxt = par[g][node]
        if not alive[nxt] and not switched:
            g, switched = 1 - g, True          # backup parent = the one toward the other booth
            nxt = par[g][node]
        node = nxt
        steps += 1
        if steps > 300:
            return False
    return bool(alive[node])


def run_two_gateways(par, near, n, alive_at, duration=100):
    sent = delivered = 0
    for t in range(duration):
        alive = alive_at(t)
        for node in range(n):
            if node in (GW0, GW1) or not alive[node]:
                continue
            sent += 1
            delivered += send_two_gateways(node, par, near, alive)
    return delivered / sent


def keep_booths_alive(f):
    """Failures only hit ordinary nodes, so all three versions are compared fairly."""
    def g(t):
        a = f(t).copy()
        a[GW1] = True
        return a
    return g


if __name__ == "__main__":
    positions = make_nodes()
    neighbours = find_neighbours(positions)
    n = len(positions)

    hops = compute_hops(neighbours)
    parents = choose_main_parents(hops, neighbours, positions)
    backups = choose_backup_parents(hops, neighbours, positions, parents)

    hops0, p0 = parents_toward(GW0, neighbours, positions)
    hops1, p1 = parents_toward(GW1, neighbours, positions)
    par = {0: p0, 1: p1}
    near = {i: (0 if hops0[i] <= hops1[i] else 1) for i in range(n)}

    def three(failures):
        failures = [keep_booths_alive(f) for f in failures]
        a = sum(run_simulation(parents, n, f, duration=100)["ratio"] for f in failures)
        b = sum(run_with_backups(parents, backups, f) for f in failures)
        c = sum(run_two_gateways(par, near, n, f) for f in failures)
        k = len(failures)
        return round(a / k, 3), round(b / k, 3), round(c / k, 3)

    print("(1 booth no backup, 1 booth + backup, 2 booths + backup)")
    for k in (1, 3, 10):
        print("random", k, "nodes: ", three([random_fail(n, k, at=0, seed=s) for s in range(1, 21)]))
    for w in (1, 3, 5, 12):
        print("stretch of", w, ":    ", three([stretch_fail(n, st, w, at=0) for st in range(10, 85, 5)]))
