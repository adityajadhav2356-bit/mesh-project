from collections import deque
import numpy as np
import matplotlib.pyplot as plt

# Reuse the functions you wrote in Step 1
from world import make_nodes, find_neighbours

GATEWAY = 0   # node 0 is the booth


def compute_hops(neighbours):
    """Work outward from the booth and label every node with its hop count."""
    hops = {GATEWAY: 0}            # the booth is 0 hops from itself
    queue = deque([GATEWAY])       # nodes waiting to be explored

    while queue:
        node = queue.popleft()                 # take the next node in line
        for nb in neighbours[node]:            # look at each of its neighbours
            if nb not in hops:                 # not labelled yet?
                hops[nb] = hops[node] + 1      # one hop further than this node
                queue.append(nb)               # explore it later

    return hops   # nodes that can't reach the booth are missing from this


def choose_main_parents(hops, neighbours, positions):
    """Each node picks, as parent, a neighbour that is one hop closer to the booth."""
    parents = {}

    for node in hops:
        if node == GATEWAY:
            continue                           # the booth has no parent

        # neighbours exactly one hop closer to the booth
        candidates = [nb for nb in neighbours[node]
                      if nb in hops and hops[nb] == hops[node] - 1]

        # if there are several, pick the one furthest toward the booth (smallest x)
        parents[node] = min(candidates, key=lambda nb: positions[nb, 0])

    return parents


def path_to_gateway(node, parents):
    """Follow parent after parent until we reach the booth."""
    path = [node]
    while node != GATEWAY:
        node = parents[node]
        path.append(node)
    return path


def draw_routes(positions, hops, parents, filename="routes.png"):
    """Draw each node coloured by hop count, with a line to its main parent."""
    plt.figure(figsize=(14, 3.5))

    # line from every node to its parent
    for node, parent in parents.items():
        plt.plot([positions[node, 0], positions[parent, 0]],
                 [positions[node, 1], positions[parent, 1]],
                 color="steelblue", linewidth=0.8, zorder=1)

    # colour each node by how many hops it is from the booth
    node_ids = list(hops.keys())
    colours = [hops[i] for i in node_ids]
    scatter = plt.scatter(positions[node_ids, 0], positions[node_ids, 1],
                          c=colours, cmap="viridis", s=30, zorder=2)

    plt.scatter(positions[GATEWAY, 0], positions[GATEWAY, 1],
                color="red", marker="*", s=250, zorder=3, label="Gateway (booth)")

    plt.colorbar(scatter, label="Hops to booth")
    plt.title("Main routes: each line goes from a node to its parent")
    plt.xlabel("Distance along the road (m)")
    plt.ylabel("Side to side (m)")
    plt.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(filename, dpi=150)
    # plt.show()


if __name__ == "__main__":
    positions = make_nodes()
    neighbours = find_neighbours(positions)

    hops = compute_hops(neighbours)
    parents = choose_main_parents(hops, neighbours, positions)

    print("Nodes that can reach the booth:", len(hops), "out of", len(positions))
    print("Largest hop count:", max(hops.values()))

    # follow the path of the node that is furthest from the booth
    far_node = max(hops, key=lambda n: hops[n])
    path = path_to_gateway(far_node, parents)
    print("Furthest node:", far_node, "with", hops[far_node], "hops")
    print("Its path to the booth:", path)

    draw_routes(positions, hops, parents)
