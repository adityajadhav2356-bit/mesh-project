import random
from collections import deque
import numpy as np

from world import make_nodes, RADIO_RANGE

GW0, GW1 = 0, 99
HEADS = list(range(4, 99, 4))        # every 4th node is a cluster head (24 heads)
HEAD_RANGE = 110                     # heads have a stronger radio than leaves (metres)
K_FAIL, M_REJOIN, PROBE_EVERY = 3, 3, 4
LOSS = 0.05


def build():
    pos = make_nodes()
    n = len(pos)
    d = lambda a, b: float(np.hypot(*(pos[a] - pos[b])))
    backbone = HEADS + [GW0, GW1]

    # --- backbone: hop counts from each booth, and every neighbour that is closer to that booth
    near_nb = {u: [v for v in backbone if v != u and d(u, v) <= HEAD_RANGE] for u in backbone}
    cands, hops = {0: {}, 1: {}}, {}
    for g, src in ((0, GW0), (1, GW1)):
        h = {src: 0}
        q = deque([src])
        while q:
            u = q.popleft()
            for v in near_nb[u]:
                if v not in h:
                    h[v] = h[u] + 1
                    q.append(v)
        hops[g] = h
        for u in backbone:
            if u != src:
                closer = [v for v in near_nb[u] if h.get(v, 1e9) < h.get(u, 1e9)]
                cands[g][u] = sorted(closer, key=lambda v: abs(pos[v, 0] - pos[src, 0]))
    near = {u: (0 if hops[0][u] <= hops[1][u] else 1) for u in backbone}

    # --- leaves: main head = nearest head in radio range, backup = second nearest
    leaves = [i for i in range(n) if i not in backbone]
    leaf_c = {}
    for i in leaves:
        hs = sorted([h for h in HEADS if d(i, h) <= RADIO_RANGE], key=lambda h: d(i, h))
        leaf_c[i] = hs[:2]
    return n, leaves, leaf_c, cands, near


def run(dead=(), fail_at=60, seconds=200, seed=1, verbose=False):
    n, leaves, leaf_c, cands, near = build()
    rng = random.Random(seed)
    miss, t0, down, good = {}, {}, {}, {}
    st = {"reroute": [], "false_down": 0, "probes": 0, "rehomed": 0}
    per_second, shown = [], [0]

    def log(t, text):
        if verbose and shown[0] < 8:
            shown[0] += 1
            print(f"t={t:3d}s  {text}")

    for t in range(seconds):
        alive = [not (t >= fail_at and i in dead) for i in range(n)]
        link = {}

        def attempt(u, p):
            key = (u, p)
            if key not in link:
                ok = alive[p] and (rng.random() > LOSS or rng.random() > LOSS)   # one retry
                link[key] = ok
                if ok:
                    miss[key] = 0
                else:
                    miss[key] = miss.get(key, 0) + 1
                    if miss[key] == 1:
                        t0[key] = t
                    if miss[key] >= K_FAIL and not down.get(key):
                        down[key], good[key] = True, 0
                        if alive[p]:
                            st["false_down"] += 1
                        else:
                            st["reroute"].append(t - t0[key] + 1)
                            kind = "leaf" if u in leaf_c else "head"
                            if kind == "leaf":
                                st["rehomed"] += 1
                            log(t, f"{kind} {u}: link to {p} DOWN after {K_FAIL} missed acks "
                                   f"-> switching ({t - t0[key] + 1} s)")
            return link[key]

        if t % PROBE_EVERY == 0:                       # probe links we think are dead
            for key in [k for k, v in down.items() if v]:
                u, p = key
                st["probes"] += 1
                if alive[p] and rng.random() > LOSS:
                    good[key] += 1
                    if good[key] >= M_REJOIN:
                        down[key], miss[key] = False, 0
                else:
                    good[key] = 0

        sent = delivered = 0
        for src in range(n):
            if src in (GW0, GW1) or not alive[src]:
                continue
            sent += 1
            ok, node = True, src
            if src in leaf_c:                          # leaf -> its head (main, else backup)
                ups = [h for h in leaf_c[src] if not down.get((src, h))]
                if not ups or not attempt(src, ups[0]):
                    ok = False
                else:
                    node = ups[0]
            if ok:                                     # head -> head -> ... -> booth
                g, switched, steps = near[node], False, 0
                while node not in (GW0, GW1) and steps < 100:
                    steps += 1
                    ups = [p for p in cands[g][node] if not down.get((node, p))]
                    if not ups:
                        if switched:
                            ok = False
                            break
                        g, switched = 1 - g, True
                        continue
                    if not attempt(node, ups[0]):
                        ok = False
                        break
                    node = ups[0]
                ok = ok and node in (GW0, GW1)
            delivered += ok
        per_second.append(delivered / sent)
    return per_second, st


if __name__ == "__main__":
    n, leaves, leaf_c, cands, near = build()
    print("heads:", len(HEADS), " leaves:", len(leaves),
          " leaves with 2 heads in range:", sum(len(v) == 2 for v in leaf_c.values()),
          " with 1:", sum(len(v) == 1 for v in leaf_c.values()),
          " with 0:", sum(len(v) == 0 for v in leaf_c.values()))
    avg = lambda a: round(sum(a) / len(a), 3)

    print("\n=== Test A: cluster head 48 dies at t=60 ===")
    run(dead={48}, verbose=True, seconds=80)
    ps, st = run(dead={48})
    orphans = [l for l, hs in leaf_c.items() if hs and all(h == 48 for h in hs)]
    print("leaves left with no head at all:", len(orphans), orphans)
    print("delivery before (t<60):", avg(ps[:60]), " during (60-63):", avg(ps[60:64]),
          " after (70+):", avg(ps[70:]))
    print("leaves that re-attached:", st["rehomed"], " mean reroute (s):",
          round(sum(st["reroute"]) / len(st["reroute"]), 1))

    print("\n=== Test B: storm kills nodes 40-59 (five heads and their leaves) at t=60 ===")
    ps, st = run(dead=set(range(40, 60)))
    print("delivery before:", avg(ps[:60]), " during (60-63):", avg(ps[60:64]),
          " after (70+):", avg(ps[70:]))
    print("control packets (probes):", st["probes"])
