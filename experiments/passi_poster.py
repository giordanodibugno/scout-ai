"""Poster experiments using the actual Passi graph and the local editor's rule set.

Before running: screen three fixed A..F layouts at 32 min by best-minus-second
mean completions, then best-minus-last, then listed order. Exact uniform random,
nearest once, MCTS 100 iterations seeds 0..3. Validate at 29/32/35 using 100..111.
Select one relocation on the winner with nearest's completion/finish/queue ranking.
For A..E,G,H,F in a chain use all 9P8 layouts, a median start, best single move
and global minimum walking time. Main deadline = earliest optimum finish + 6.
"""

import argparse
from collections import Counter
from dataclasses import replace
from itertools import permutations
import json
from math import perm
from pathlib import Path
from statistics import mean

from campus_orders import enumerate_orders
from scout_ai.evaluate_passi import policy_game, save_rows
from scout_ai.passi_ui import run_settings
from scout_ai.pathfinding import astar_path
from scout_ai.scenarios import PASSI_V1_CANDIDATE_SITES as SITES, passi_v1


LAYOUTS = {
    "ovest_est": ("C5","C7","C1","C8","C4","C6"),
    "nord_sud": ("C7","C1","C8","C2","C6","C9"),
    "incrociata": ("C8","C5","C3","C7","C2","C4"),
}
BRANCH = "ABCDEF"
CHAIN = "ABCDEGHF"


def settings(ids, sites, deadline):
    tokens = ("buono","mappa","codice","sigillo") if ids == BRANCH else tuple("pass_"+b for b in ids)
    stages = (0,0,1,1,2,3) if ids == BRANCH else range(len(ids))
    rules = {b:dict(required_items=[tokens[i]], consumed_items=[tokens[i]], reward_items=list(tokens[i+1:i+2]))
             for b,i in zip(ids,stages,strict=True)}
    return dict(bases=dict(zip(ids,sites,strict=True)), seed=100, deadline=deadline,
                policies=["nearest","random","mcts"], editor=dict(items=list(tokens),
                starting_items=[tokens[0]],rules=rules,final_prerequisites=[]))


def game(config, policy, seed):
    report, events = policy_game(config,policy,seed)
    return dict(policy=policy,seed=seed,completed=report["completed_patrols"],queue=report["total_queue_wait_time"],
                finishes=[p["finish_time"] for p in report["patrols"]], steps=report["simulated_steps"],
                services=[(e.time,e.patrol_id,e.base_id) for e in events if e.kind=="service_started"])


def strategies(out):
    summaries, games, orders = [], [], []
    def block(label, sites, deadline, seeds):
        cfg,_,_ = run_settings(settings(BRANCH,sites,deadline))
        exact = list(enumerate_orders(cfg))
        assert len(exact) == 4**len(cfg.patrol_ids)
        feasible = {(tuple(r["finishes"]),r["queue"]) for r in exact}
        runs = [game(cfg,"nearest",None), *[game(cfg,"mcts",seed) for seed in seeds]]
        for r in runs:
            assert (tuple(r["finishes"]),r["queue"]) in feasible
        games.extend(r | dict(label=label,deadline=deadline) for r in runs)
        orders.extend(r | dict(label=label,deadline=deadline) for r in exact)
        means = [runs[0]["completed"],mean(r["completed"] for r in exact),mean(r["completed"] for r in runs[1:])]
        summaries.append(dict(label=label,sites=sites,deadline=deadline,means=means,
                              exact_hist=dict(Counter(r["completed"] for r in exact)),
                              mcts_hist=dict(Counter(r["completed"] for r in runs[1:]))))
        a,b,c = sorted(means,reverse=True)
        return a-b,a-c

    winner = max(LAYOUTS, key=lambda name:block(name,LAYOUTS[name],32,range(4)))
    start = LAYOUTS[winner]
    # Keep the other examples reproducible on the same held-out seeds.
    for name,sites in LAYOUTS.items():
        if name != winner:
            block(name+"_check",sites,32,range(100,112))
    rows = []
    for sites in [start]+[start[:i]+(s,)+start[i+1:] for i in range(6) for s in SITES if s not in start]:
        cfg,_,_ = run_settings(settings(BRANCH,sites,32))
        row = game(cfg,"nearest",None)
        rows.append(row | dict(sites=sites,finish_sum=sum(t or 33 for t in row["finishes"])))
    chosen = min(rows,key=lambda r:(-r["completed"],r["finish_sum"],r["queue"],r["sites"]))["sites"]
    for label,sites in (("initial",start),("relocation",chosen)):
        for deadline in (29,32,35):
            block(label,sites,deadline,range(100,112))
        dump(out,label+"_editor",settings(BRANCH,sites,32))
    save_rows(out,"strategies.jsonl",summaries)
    save_rows(out,"games.jsonl",games)
    save_rows(out,"orders.jsonl",orders)
    save_rows(out,"moves.jsonl",rows)
    print(winner,summaries,flush=True)


def dump(out, name, value):
    (out/(name+".json")).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def placements(out):
    src = passi_v1()
    costs = {(a,b):astar_path(src,a,b).cost for a in ("P",*SITES) for b in SITES}
    def walk(layout):
        return sum(costs[a,b] for a,b in zip(("P",*layout),layout))
    landscape = sorted((walk(layout),layout) for layout in permutations(SITES,8))
    assert len(landscape)==perm(9,8)
    minimum = landscape[0][0]
    winners = [layout for w,layout in landscape if w==minimum]
    # A central rank avoids selecting an unusually inefficient assignment.
    w0,start = landscape[len(landscape)//2]
    optimum = min(winners,key=lambda s:(sum(a!=b for a,b in zip(s,start)),s))
    neighbors = [start[:i]+(s,)+start[i+1:] for i in range(8) for s in SITES if s not in start]
    moved = min(neighbors,key=lambda s:(walk(s),s))
    cfg,_,_ = run_settings(settings(CHAIN,start,100))
    duration = sum(b.duration for b in cfg.bases)
    spacing = max(b.duration for b in cfg.bases)
    deadline = minimum + duration + 6
    rows = []
    for label,sites in (("initial",start),("single",moved),("optimal",optimum)):
        dump(out,"chain_"+label+"_editor",settings(CHAIN,sites,deadline))
        for limit in (deadline-3,deadline,deadline+3):
            c,_,_ = run_settings(settings(CHAIN,sites,limit))
            for n in (4,6,10):
                cfg = c if n==4 else replace(c,patrol_ids=tuple(f"P{i:02}" for i in range(1,n+1)))
                row = game(cfg,"nearest",None)
                expected = [walk(sites)+duration+i*spacing for i in range(n)]
                assert row["finishes"]==[t if t<=limit else None for t in expected]
                rows.append(row | dict(label=label,sites=sites,walk=walk(sites),patrols=n,deadline=limit))
    # Independent checks at intermediate placements across the full range of costs.
    for w,sites in landscape[::len(landscape)//32]:
        cfg,_,_=run_settings(settings(CHAIN,sites,150))
        r=game(cfg,"nearest",None)
        assert r["finishes"]==[w+duration+i*spacing for i in range(4)]
    dump(out,"landscape",dict(count=len(landscape),hist=dict(Counter(w for w,_ in landscape)),
                             optimum=minimum,median=w0,winners=winners,deadline=deadline))
    save_rows(out,"chains.jsonl",rows)
    print("chain",start,moved,optimum,minimum,w0,deadline)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase",choices=("strategies","placements","all"),default="all",nargs="?")
    p.add_argument("--output",type=Path,default=Path("results/passi_poster"))
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for fn in (strategies,placements):
        if args.phase in (fn.__name__,"all"):
            fn(args.output)
