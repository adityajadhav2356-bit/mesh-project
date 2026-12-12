import numpy as np
import matplotlib.pyplot as plt

# ---- Settings (same as RULES.md) ----
NUM_NODES = 100       # how many dots
ROAD_LENGTH = 1000    # metres
ROAD_WIDTH = 20       # metres (nodes sit up to 10 m either side of the centre line)
RADIO_RANGE = 40      # metres: nodes closer than this can hear each other
SEED = 42             # makes the "random" numbers the same every run


def make_nodes(seed=SEED):
    """Return a list of (x, y) positions, one row per node."""
    rng = np.random.default_rng(seed)

    # Spread the nodes evenly along the road: 0, 10.1, 20.2, ... 1000
    xs = np.linspace(0, ROAD_LENGTH, NUM_NODES)

    # Add a small random wiggle (up to 3 m) so it looks natural.
    # We skip node 0 so the gateway stays exactly at x = 0.
    xs[1:] += rng.uniform(-3, 3, NUM_NODES - 1)
    xs = np.clip(xs, 0, ROAD_LENGTH)   # keep everyone on the road

    # Random side-to-side position, like lamp-posts on both sides
    ys = rng.uniform(-ROAD_WIDTH / 2, ROAD_WIDTH / 2, NUM_NODES)
    ys[0] = 0                          # gateway sits in the middle

    return np.column_stack((xs, ys))   # join x and y into one table


def find_neighbours(positions):
    """Return a dictionary: node number -> list of neighbour node numbers."""
    n = len(positions)
    neighbours = {i: [] for i in range(n)}   # start with empty lists

    for i in range(n):
        for j in range(i + 1, n):            # check each pair once
            dx = positions[i, 0] - positions[j, 0]
            dy = positions[i, 1] - positions[j, 1]
            distance = np.hypot(dx, dy)      # straight-line distance

            if distance <= RADIO_RANGE:      # close enough to hear each other
                neighbours[i].append(j)
                neighbours[j].append(i)

    return neighbours


def draw_world(positions, neighbours, filename="world.png"):
    """Draw the nodes and the radio links between them."""
    plt.figure(figsize=(14, 3))

    # Draw a thin grey line for every link
    for i in neighbours:
        for j in neighbours[i]:
            if i < j:                        # draw each link only once
                plt.plot([positions[i, 0], positions[j, 0]],
                         [positions[i, 1], positions[j, 1]],
                         color="lightgrey", linewidth=0.5, zorder=1)

    # Draw the normal nodes as blue dots
    plt.scatter(positions[1:, 0], positions[1:, 1],
                color="royalblue", s=25, zorder=2, label="Node")

    # Draw the gateway as a big red star
    plt.scatter(positions[0, 0], positions[0, 1],
                color="red", marker="*", s=250, zorder=3, label="Gateway (booth)")

    plt.title("Procession route: 100 nodes, grey lines = radio links")
    plt.xlabel("Distance along the road (m)")
    plt.ylabel("Side to side (m)")
    plt.legend(loc="upper right")
    plt.tight_layout()
    plt.savefig(filename, dpi=150)           # save a picture file
    # plt.show()                               # and show it on screen


# This part runs only when you type:  python world.py
if __name__ == "__main__":
    positions = make_nodes()
    neighbours = find_neighbours(positions)

    counts = [len(neighbours[i]) for i in neighbours]
    print("Number of nodes:", len(positions))
    print("Fewest neighbours any node has:", min(counts))
    print("Most neighbours any node has:", max(counts))
    print("Average neighbours per node:", round(sum(counts) / len(counts), 1))
    print("Gateway (node 0) position:", positions[0])

    draw_world(positions, neighbours)
