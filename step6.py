import numpy as np

from world import make_nodes, find_neighbours
from routing import compute_hops, choose_main_parents, GATEWAY
from backup import choose_backup_parents
from sim import run_simulation, random_fail, stretch_fail


def send_message_backup(source, parents, backups, alive):
    """Like send_message, but if the next node is dead, try the backup parent."""
    node = source
    steps = 0
    while node != GATEWAY:
        if not alive[node]:
            return False
        nxt = parents[node]
        if not alive[nxt] and node in backups:   # main parent dead? use the backup
            nxt = backups[node]
        node = nxt
        steps += 1
        if steps > 200:                          # safety: never loop forever
            return False
    return True


def run_with_backups(parents, backups, alive_at, duration=100):
    sent = 0
    delivered = 0
    for t in range(duration):
        alive = alive_at(t)
        for node in parents:
            if not alive[node]:
                continue
            sent += 1
            if send_message_backup(node, parents, backups, alive):
                delivered += 1
    return delivered / sent


def compare(parents, backups, failures):
    """Average over several failure patterns. Returns (no backup, with backup)."""
    a = b = 0
    for f in failures:
        a += run_simulation(parents, n, f, duration=100)["ratio"]
        b += run_with_backups(parents, backups, f)
    return round(a / len(failures), 3), round(b / len(failures), 3)


if __name__ == "__main__":
    positions = make_nodes()
    neighbours = find_neighbours(positions)
    hops = compute_hops(neighbours)
    parents = choose_main_parents(hops, neighbours, positions)
    backups = choose_backup_parents(hops, neighbours, positions, parents)
    n = len(positions)

    # the same two tests as Step 5, one pattern each (failure from second 0)
    for name, f in [("random 10 (seed 1)", random_fail(n, 10, at=0)),
                    ("stretch of 5      ", stretch_fail(n, 40, 5, at=0))]:
        print(name, compare(parents, backups, [f]))

    print()
    print("Average over many failure patterns  (no backup, with backup)")
    for k in (1, 3, 10):
        fs = [random_fail(n, k, at=0, seed=s) for s in range(1, 21)]
        print("random", k, "nodes:", compare(parents, backups, fs))
    for w in (1, 3, 5):
        fs = [stretch_fail(n, st, w, at=0) for st in range(10, 90, 10)]
        print("stretch of", w, ":    ", compare(parents, backups, fs))
