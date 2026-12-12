import numpy as np
import matplotlib.pyplot as plt

# Reuse everything from Steps 1 and 2
from world import make_nodes, find_neighbours
from routing import compute_hops, choose_main_parents, GATEWAY


def choose_backup_parents(hops, neighbours, positions, parents):
    """Give each node a second parent, as far from the main parent as possible."""
    backups = {}

    for node in hops:
        if node == GATEWAY:
            continue                               # the booth needs no parent

        main = parents[node]

        # neighbours that are closer to the booth AND are not the main parent
        candidates = [nb for nb in neighbours[node]
                      if nb in hops
                      and hops[nb] < hops[node]
                      and nb != main]

        if not candidates:
            continue                               # this node has no backup option

        # pick the candidate furthest away from the main parent
        main_pos = positions[main]
        backups[node] = max(
            candidates,
            key=lambda nb: np.hypot(positions[nb, 0] - main_pos[0],
                                    positions[nb, 1] - main_pos[1]))

    return backups


def draw_with_backups(positions, parents, backups, filename="backups.png"):
    """Blue solid line = main parent. Orange dashed line = backup parent."""
    plt.figure(figsize=(14, 3.5))

    for node, backup in backups.items():
        plt.plot([positions[node, 0], positions[backup, 0]],
                 [positions[node, 1], positions[backup, 1]],
                 color="darkorange", linestyle="--", linewidth=0.8, zorder=1)

    for node, parent in parents.items():
        plt.plot([positions[node, 0], positions[parent, 0]],
                 [positions[node, 1], positions[parent, 1]],
                 color="steelblue", linewidth=0.8, zorder=2)

    plt.scatter(positions[1:, 0], positions[1:, 1], color="black", s=15, zorder=3)
    plt.scatter(positions[GATEWAY, 0], positions[GATEWAY, 1],
                color="red", marker="*", s=250, zorder=4)

    # empty lines just to create the legend entries
    plt.plot([], [], color="steelblue", label="Main parent")
    plt.plot([], [], color="darkorange", linestyle="--", label="Backup parent")

    plt.title("Each node: main parent (blue) and backup parent (orange)")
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
    backups = choose_backup_parents(hops, neighbours, positions, parents)

    total = len(parents)                       # every node except the booth
    print("Nodes with a backup parent:", len(backups), "out of", total)
    print("Nodes with NO backup:", total - len(backups))

    no_backup = [n for n in parents if n not in backups]
    print("Which ones:", no_backup)

    # show one example
    example = 50
    print("Example node", example,
          "-> main parent:", parents[example],
          "| backup parent:", backups.get(example, "none"))

    draw_with_backups(positions, parents, backups)
