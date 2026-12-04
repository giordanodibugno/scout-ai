"""Audit the Passi paper results from street edges, archived runs and an optional replica."""

import argparse
from collections import Counter, defaultdict
from itertools import pairwise
import json
from math import inf, perm
from pathlib import Path

from passi_poster import BRANCH, CHAIN, SITES, settings
from scout_ai.evaluate_passi import policy_game
from scout_ai.passi_ui import run_settings
from scout_ai.scenarios import passi_v1


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def walk_histogram(config):
    # Floyd-Warshall on the actual street edges, without A* or coordinates.
    idx = {node:i for i,node in enumerate(config.nodes)}
    n = len(idx)
    d = [[0 if i==j else inf for j in range(n)] for i in range(n)]
    for e in config.edges:
        i,j = idx[e.origin],idx[e.destination]
        d[i][j] = d[j][i] = e.travel_time
    for k in range(n):
        for i in range(n):
            for j in range(n):
                d[i][j] = min(d[i][j],d[i][k]+d[k][j])
    def distance(a,b):
        return d[idx[a]][idx[b]]

    # Count routes by visited subset, last site and cost, without enumerating layouts.
    states = {(1<<i,i):Counter({distance(config.start_node,site):1}) for i,site in enumerate(SITES)}
    for _ in range(1,len(CHAIN)):
        following = defaultdict(Counter)
        for (mask,i),counts in states.items():
            for j,site in enumerate(SITES):
                if mask & (1<<j):
                    continue
                cost = distance(SITES[i],site)
                totals = following[mask | (1<<j),j]
                for w,count in counts.items():
                    totals[w+cost] += count
        states = following
    histogram = Counter()
    for counts in states.values():
        histogram.update(counts)
    return distance,histogram


def verify(directory, replica):
    original = passi_v1()
    assert (original.start_node,len(original.nodes),len(original.edges)) == ("P",33,43)
    distance,hist = walk_histogram(original)
    landscape = json.loads((directory/"landscape.json").read_text())
    assert hist == {int(w):count for w,count in landscape["hist"].items()}
    assert sum(hist.values()) == landscape["count"] == perm(9,8)
    assert min(hist) == landscape["optimum"] and hist[min(hist)] == len(landscape["winners"])
    chain_rows = read_rows(directory/"chains.jsonl")
    assert len(chain_rows)==27
    for row in chain_rows:
        sites=row["sites"]
        w=sum(distance(a,b) for a,b in pairwise(["P",*sites]))
        assert w==row["walk"]
        finishes=[w+17+3*i for i in range(row["patrols"])]
        assert row["finishes"] == [t if t<=row["deadline"] else None for t in finishes]
    # Deadlines chosen after the main experiment, in a range where the median
    # layout can itself finish. Check each prediction in a fresh real game.
    for limit in (60,70,75):
        comparison = {}
        for row in chain_rows:
            if row["deadline"]!=landscape["deadline"] or row["patrols"]!=4:
                continue
            cfg,_,_=run_settings(settings(CHAIN,row["sites"],limit))
            report,_=policy_game(cfg,"nearest",None)
            expected=sum(row["walk"]+17+3*i <= limit for i in range(4))
            assert report["completed_patrols"]==expected
            comparison[row["label"]]=expected
        print(limit,comparison)

    grouped = defaultdict(list)
    for row in read_rows(directory/"orders.jsonl"):
        grouped[row["label"],row["deadline"]].append(row)
    for key,orders in grouped.items():
        assert len({tuple(r["orders"]) for r in orders}) == len(orders) == 256
    samples = []
    for row in read_rows(directory/"strategies.jsonl"):
        orders=grouped[row["label"],row["deadline"]]
        assert sum(r["completed"] for r in orders)/256 == row["means"][1]
        if row["label"] not in ("initial","relocation") or row["deadline"]!=32:
            continue
        config,_,_=run_settings(settings(BRANCH,row["sites"],32))
        assert config.edges == original.edges and config.node_positions == original.node_positions
        keyed = {tuple(r["orders"]):r for r in orders}
        for seed in range(400,464):
            result,events = policy_game(config,"random",seed)
            visits={p:[] for p in config.patrol_ids}
            for e in events:
                if e.kind=="queue_entered" and e.base_id in "ABCD":
                    visits[e.patrol_id].append(e.base_id)
            # A team still travelling to its second choice has an unobserved suffix.
            possible=[r for order,r in keyed.items() if all(o.startswith("".join(visits[p]))
                      for o,p in zip(order,config.patrol_ids,strict=True))]
            finishes=[p["finish_time"] for p in result["patrols"]]
            assert any(r["finishes"]==finishes and r["queue"]==result["total_queue_wait_time"] for r in possible)
            samples.append(result["completed_patrols"])
    assert len(samples)==128
    if replica is not None:
        files = sorted(directory.glob("*.json*"))
        assert files and [p.name for p in files]==sorted(p.name for p in replica.glob("*.json*"))
        for path in files:
            assert path.read_bytes()==(replica/path.name).read_bytes(),path.name
        print(len(files),"registri e configurazioni identici nella replica.")
    print("Confermati istogramma dei cammini, tempi individuali e 128 partite del selettore casuale.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("results/passi_poster"))
    parser.add_argument("--replica",type=Path)
    args=parser.parse_args()
    verify(args.output,args.replica)
