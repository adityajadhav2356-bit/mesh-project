import numpy as np

# Reuse everything from Steps 1 and 2
from world import make_nodes, find_neighbours
from routing import compute_hops, choose_main_parents, GATEWAY

DURATION = 300   # seconds, same as RULES.md


def send_message(source, parents, alive):
    """Follow the chain of parents. Return True if the message reaches the booth."""
    node = source
    while node != GATEWAY:
        if not alive[node]:        # this node (or one on the way) is dead
            return False           # message lost
        node = parents[node]       # hand it to the next node closer to the booth
    return True                    # reached the booth


def run_simulation(parents, num_nodes, alive_at, duration=DURATION):
    """
    Pretend 'duration' seconds pass. Every second, every working node sends 1 message.
    alive_at(t) must return a list of True/False: which nodes work at second t.
    """
    sent = 0
    delivered = 0
    per_second = []                # delivery ratio for each second (used for graphs later)

    for t in range(duration):
        alive = alive_at(t)        # who is working right now?
        sent_now = 0
        delivered_now = 0

        for node in parents:       # every node that has a parent = every node except the booth
            if not alive[node]:    # a dead node sends nothing
                continue
            sent_now += 1
            if send_message(node, parents, alive):
                delivered_now += 1

        sent += sent_now
        delivered += delivered_now
        per_second.append(delivered_now / sent_now)

    return {
        "sent": sent,
        "delivered": delivered,
        "ratio": delivered / sent,
        "per_second": per_second,
    }


def random_fail(n, k, at=60, seed=1):
    """k random nodes die at second 'at'."""
    rng = np.random.default_rng(seed)
    dead = rng.choice(np.arange(1, n), size=k, replace=False)   # never the booth

    def alive_at(t):
        alive = np.ones(n, dtype=bool)
        if t >= at:
            alive[dead] = False
        return alive
    return alive_at


def stretch_fail(n, start, width, at=60):
    """'width' nodes in a row die at second 'at' (a blocked stretch of road)."""
    def alive_at(t):
        alive = np.ones(n, dtype=bool)
        if t >= at:
            alive[start:start + width] = False
        return alive
    return alive_at


if __name__ == "__main__":
    positions = make_nodes()
    neighbours = find_neighbours(positions)
    hops = compute_hops(neighbours)
    parents = choose_main_parents(hops, neighbours, positions)
    n = len(positions)

    nothing = lambda t: np.ones(n, dtype=bool)
    print("no failure:  ", round(run_simulation(parents, n, nothing)["ratio"], 3))
    print("random 10:   ", round(run_simulation(parents, n, random_fail(n, 10))["ratio"], 3))
    print("stretch of 5:", round(run_simulation(parents, n, stretch_fail(n, 40, 5))["ratio"], 3))
