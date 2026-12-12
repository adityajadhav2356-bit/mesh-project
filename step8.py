import random
import numpy as np

from world import make_nodes, find_neighbours
from step7 import parents_toward, GW0, GW1

K_FAIL = 3          # missed acks in a row before a parent is called dead
M_REJOIN = 3        # good probes in a row before a dead parent is trusted again
PROBE_EVERY = 4     # seconds between probes of a parent we think is dead
LOSS = 0.05         # chance one radio attempt is lost in normal weather
RAIN_LOSS = 0.35    # chance one radio attempt is lost in heavy rain


def build():
    positions = make_nodes()
    neighbours = find_neighbours(positions)
    n = len(positions)
    hops0, p0 = parents_toward(GW0, neighbours, positions)
    hops1, p1 = parents_toward(GW1, neighbours, positions)
    near = {i: (0 if hops0[i] <= hops1[i] else 1) for i in range(n)}
    return n, {0: p0, 1: p1}, near


def run(k_fail=K_FAIL, dead=(), fail_at=60, rain=None, seconds=200, seed=1, verbose=False):
    n, par, near = build()
    rng = random.Random(seed)
    miss, t0, down, good = {}, {}, {}, {}
    stats = {"reroute": [], "false_down": 0, "true_down": 0, "probes": 0}
    per_second = []

    shown = [0]

    def log(t, text):
        if verbose and shown[0] < 6:          # print only the first few events
            shown[0] += 1
            print(f"t={t:3d}s  {text}")

    for t in range(seconds):
        alive = [not (t >= fail_at and i in dead) for i in range(n)]
        loss = RAIN_LOSS if (rain and rain[0] <= t < rain[1]) else LOSS
        link = {}

        def attempt(u, g):
            key = (u, g)
            if key not in link:
                p = par[g][u]
                ok = alive[p] and (rng.random() > loss or rng.random() > loss)  # one retry
                link[key] = ok
                if ok:
                    miss[key] = 0
                else:
                    miss[key] = miss.get(key, 0) + 1
                    if miss[key] == 1:
                        t0[key] = t
                    if miss[key] >= k_fail and not down.get(key):
                        down[key] = True
                        good[key] = 0
                        if alive[p]:
                            stats["false_down"] += 1
                            log(t, f"node {u}: parent {p} marked DOWN but it is alive (false alarm)")
                        else:
                            stats["true_down"] += 1
                            stats["reroute"].append(t - t0[key] + 1)
                            log(t, f"node {u}: parent {p} DOWN after {k_fail} missed acks, "
                                   f"switching to other booth (reroute {t - t0[key] + 1} s)")
            return link[key]

        for key in [k for k, v in down.items() if v]:           # probe nodes we think are dead
            if t % PROBE_EVERY == 0:
                u, g = key
                p = par[g][u]
                stats["probes"] += 1
                if alive[p] and rng.random() > loss:
                    good[key] += 1
                    if good[key] >= M_REJOIN:
                        down[key] = False
                        miss[key] = 0
                        log(t, f"node {u}: parent {p} trusted again after {M_REJOIN} good probes")
                else:
                    good[key] = 0

        sent = delivered = 0
        for src in range(n):
            if src in (GW0, GW1) or not alive[src]:
                continue
            sent += 1
            node, g, switched, ok = src, near[src], False, True
            while node not in (GW0, GW1):
                if down.get((node, g)):
                    if switched or down.get((node, 1 - g)):
                        ok = False
                        break
                    g, switched = 1 - g, True
                if not attempt(node, g):
                    ok = False
                    break
                node = par[g][node]
            delivered += ok
        per_second.append(delivered / sent)

    return per_second, stats


if __name__ == "__main__":
    dead = set(range(20, 25))          # a blocked stretch of 5 nodes at second 60
    print("=== Test A: 5 nodes in a row die at t=60 (first events) ===")
    run(dead=dead, verbose=True, seconds=80)
    per_sec, st = run(dead=dead)
    avg = lambda a: round(sum(a) / len(a), 3)
    print()
    print("delivery before failure (t<60):     ", avg(per_sec[:60]))
    print("delivery during detection (t=60-63):", avg(per_sec[60:64]))
    print("delivery after healing (t=70-199):  ", avg(per_sec[70:]))
    print("time to reroute (s): mean", round(sum(st["reroute"]) / len(st["reroute"]), 1),
          " max", max(st["reroute"]), " nodes that rerouted:", len(st["reroute"]))
    print("control packets (probes):", st["probes"])

    print()
    print("=== Test B: heavy rain t=100-140, nobody really fails ===")
    for k in (1, 3):
        _, s = run(k_fail=k, rain=(100, 140), seconds=200)
        print(f"missed acks needed = {k}:  false alarms = {s['false_down']}")
