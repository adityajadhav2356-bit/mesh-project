import random
import matplotlib
matplotlib.use("Agg")          # save pictures, never open a window
import matplotlib.pyplot as plt

import step8   # flat design: every node has a parent toward each booth
import step9   # hierarchy: leaves -> cluster heads -> booths

TRIALS = 10      # different failure patterns per setting
SECONDS = 120    # failure at t=60, measured from t=70 onward


def avg(a):
    return sum(a) / len(a)


def random_dead(k, seed):
    """k scattered nodes (never a booth)."""
    return set(random.Random(seed).sample(range(1, 99), k))


def area_dead(w, seed):
    """w nodes in a row, at a random place on the road (never a booth)."""
    s = random.Random(seed).randint(1, 99 - w)
    return set(range(s, s + w))


def measure(make_dead, size):
    flat = hier = 0
    for s in range(1, TRIALS + 1):
        dead = make_dead(size, s)
        flat += avg(step8.run(dead=dead, seconds=SECONDS, seed=s)[0][70:])
        hier += avg(step9.run(dead=dead, seconds=SECONDS, seed=s)[0][70:])
    return round(flat / TRIALS, 3), round(hier / TRIALS, 3)


if __name__ == "__main__":
    random_sizes = [1, 3, 10, 20]
    area_sizes = [5, 10, 20]

    print("delivery among surviving nodes after healing (flat, hierarchy)")
    print("--- random failures ---")
    rand_res = []
    for k in random_sizes:
        r = measure(random_dead, k)
        rand_res.append(r)
        print(f"random {k:2d} nodes:  {r}")
    print("--- area failures (blocked stretch) ---")
    area_res = []
    for w in area_sizes:
        r = measure(area_dead, w)
        area_res.append(r)
        print(f"stretch of {w:2d}:    {r}")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, title, sizes, res in (
            (axes[0], "Random failures", random_sizes, rand_res),
            (axes[1], "Area failures (blocked stretch)", area_sizes, area_res)):
        x = list(range(len(sizes)))
        ax.bar([i - 0.2 for i in x], [r[0] for r in res], 0.4, label="Flat")
        ax.bar([i + 0.2 for i in x], [r[1] for r in res], 0.4, label="Hierarchy")
        ax.set_xticks(x)
        ax.set_xticklabels([str(s) for s in sizes])
        ax.set_xlabel("nodes failed")
        ax.set_title(title)
        ax.set_ylim(0, 1.05)
    axes[0].set_ylabel("delivery ratio (surviving nodes)")
    axes[0].legend()
    plt.tight_layout()
    plt.savefig("results.png", dpi=150)
    print("\nsaved results.png")
