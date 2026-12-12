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
    Pretend 'duration' seconds pass. Every second, every node sends 1 message.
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


if __name__ == "__main__":
    positions = make_nodes()
    neighbours = find_neighbours(positions)
    hops = compute_hops(neighbours)
    parents = choose_main_parents(hops, neighbours, positions)
    n = len(positions)

    # Nothing is broken: every node is alive at every second
    nothing_broken = lambda t: np.ones(n, dtype=bool)

    result = run_simulation(parents, n, nothing_broken)

    print("Messages sent:     ", result["sent"])
    print("Messages delivered:", result["delivered"])
    print("Delivery ratio:    ", round(result["ratio"], 3))