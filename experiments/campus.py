"""Run the campus experiments defined in PROTOCOLLO_CAMPUS.md."""

import argparse
from collections import Counter
from dataclasses import asdict, replace
from itertools import permutations
from math import perm
from pathlib import Path
from random import Random
from statistics import mean, median
from time import perf_counter

from scout_ai.decisions import choose_nearest_base, make_random_selector
from scout_ai.domain import BaseConfig, Edge, EventKind, GameConfig, NodePosition
from scout_ai.evaluate_passi import save_rows
from scout_ai.evaluation import evaluate_game
from scout_ai.mcts import run_mcts_game
from scout_ai.optimization import evaluate_placement, search_annealing, search_local, search_random
from scout_ai.pathfinding import astar_path
from scout_ai.runner import run_game


GATES = {"three": (0, 2, 4), "outer": (0, 4), "central": (2,)}
SITES = ("1,0", "1,2", "1,4", "2,1", "2,3", "3,0", "3,4", "4,1", "4,3", "5,0", "5,4", "6,2")
POLICY_LAYOUT = ("1,2", "3,0", "1,0", "4,1", "5,4", "6,2")
CHAIN_TIMES = (2, 3, 2, 3, 2, 1)


def chain(layout, times):
    ids = "ABCDEGHI"[:len(layout)-1] + "F"
    return tuple(BaseConfig(b, site, duration, 1,
                            prerequisites=frozenset(ids[i-1:i]) if i else frozenset())
                 for i, (b, site, duration) in enumerate(zip(ids, layout, times, strict=True)))


def grid(name, width, height, bases, patrols, deadline, gates=None):
    positions = tuple(NodePosition(f"{x},{y}", x, y) for x in range(width) for y in range(height))
    edges = []
    for p in positions:
        if p.x+1 < width and (gates is None or p.x != 2 or p.y in gates):
            edges.append(Edge(p.node_id, f"{p.x+1},{p.y}", 1))
        if p.y+1 < height:
            edges.append(Edge(p.node_id, f"{p.x},{p.y+1}", 1))
    return GameConfig(name, tuple(p.node_id for p in positions), tuple(edges), bases,
                      tuple(f"P{i:02}" for i in range(1, patrols+1)), "0,2", deadline,
                      automatic_base_entry=False, node_positions=positions)


def campus(name, *, strategy, deadline):
    if strategy:
        items = ("buono", "mappa", "codice", "sigillo")
        bases = []
        for i, (site, t, stage) in enumerate(zip(POLICY_LAYOUT, (5,2,3,2,2,1), (0,0,1,1,2,3), strict=True)):
            needed = frozenset([items[stage]])
            bases.append(BaseConfig("ABCDEF"[i], site, t, 1, required_items=needed,
                                    consumed_items=needed, reward_items=frozenset(items[stage+1:stage+2])))
        return replace(grid(name, 7, 5, tuple(bases), 6, deadline, GATES[name]),
                       starting_items=frozenset(["buono"]))
    return grid(name, 7, 5, chain(SITES[:6], CHAIN_TIMES), 6, deadline, GATES[name])


def play(config, policy, seed, *, iterations=16):
    work = []
    start = perf_counter()
    if policy == "mcts":
        state = run_mcts_game(config, iterations=iterations, seed=seed,
                              on_decision=lambda r: work.append(r.simulated_steps))
    else:
        selector = choose_nearest_base if policy == "nearest" else make_random_selector(seed)
        state = run_game(config, selector)
    elapsed = perf_counter()-start
    report = evaluate_game(state)
    for p in report.patrols:
        assert p.travel_time+p.queue_wait_time+p.voluntary_wait_time+p.service_time == (p.finish_time or report.ended_at)
    first = {}
    for e in state.events:
        if e.kind == EventKind.QUEUE_ENTERED:
            first.setdefault(e.patrol_id, e.base_id)
    row = dict(map=config.scenario_id, deadline=config.deadline, policy=policy, seed=seed,
               completed=report.completed_patrols, queue=report.total_queue_wait_time,
               travel=sum(p.travel_time for p in report.patrols), seconds=elapsed,
               search_steps=sum(work), searches=len(work), events=len(state.events), end=report.ended_at,
               iterations=iterations if policy=="mcts" else None,
               first=first, finishes=[p.finish_time for p in report.patrols])
    return row, state.events


def policy_block(name, deadline, validation, rows, traces):
    config = campus(name, strategy=True, deadline=deadline)
    means = []
    for policy, seeds in (("nearest", [None]), ("random", range(100,228) if validation else range(32)),
                          ("mcts", range(100,112) if validation else range(4))):
        values = []
        for seed in seeds:
            row, events = play(config, policy, seed)
            row["phase"] = "validation" if validation else "selection"
            rows.append(row)
            values.append(row["completed"])
            if seed in (None, 100 if validation else 0):
                traces.append({k:row[k] for k in ("map","deadline","phase","policy","seed")} |
                              {"events":[asdict(e) for e in events]})
        means.append(mean(values))
    best, second, last = sorted(means, reverse=True)
    print(name, deadline, means, flush=True)
    return best-second, best-last


def policies(output):
    rows, traces = [], []
    scores = {name:policy_block(name,30,False,rows,traces) for name in GATES}
    selected = max(scores, key=scores.get)
    for deadline in (27,30,33):
        policy_block(selected,deadline,True,rows,traces)
    save_rows(output, "policies.jsonl", rows)
    save_rows(output, "traces.jsonl", traces)


def sampled(seed, exclude=()):
    rng = Random(seed)
    layouts = []
    while len(layouts) < 21:
        trial = tuple(rng.sample(SITES, 6))
        if trial not in layouts and trial not in exclude:
            layouts.append(trial)
    return layouts


def prediction(walk, deadline):
    last_service = walk + sum(CHAIN_TIMES)
    return [t if t <= deadline else None for t in range(last_service, last_service+6*max(CHAIN_TIMES), max(CHAIN_TIMES))]


def verify_layout(config, layout, walk):
    game = replace(config, bases=chain(layout, CHAIN_TIMES))
    row, _ = play(game, "nearest", None)
    assert row["finishes"] == prediction(walk, config.deadline)
    return row | {"layout": layout, "walk": walk}


def landscape(name):
    config = campus(name, strategy=False, deadline=31)
    d = {a:{b:astar_path(config,a,b).cost for b in SITES} for a in (config.start_node,*SITES)}

    def walk(layout):
        a,b,c,h,e,f = layout
        return d[config.start_node][a]+d[a][b]+d[b][c]+d[c][h]+d[h][e]+d[e][f]

    histogram = Counter()
    winners = []
    best = float("inf")
    for layout in permutations(SITES,6):
        cost = walk(layout)
        histogram[cost] += 1
        if cost < best:
            best, winners = cost, []
        if cost == best:
            winners.append(layout)
    assert sum(histogram.values()) == perm(12,6)
    return walk, winners, histogram


def compare_searches(config, start, walk, best, output):
    rows = []
    for method in ("local","random","annealing"):
        for seed in ([None] if method=="local" else range(4)):
            if method=="local":
                run = search_local(config, SITES, max_evaluations=70)
            elif method=="random":
                run = search_random(config, SITES, max_evaluations=70, seed=seed)
            else:
                run = search_annealing(config,SITES,max_evaluations=70,seed=seed,
                                       initial_temperature=40,cooling_rate=0.9,max_proposals=280)
            layout = tuple(site for _,site in run.best.base_nodes)
            assert walk(layout) >= best and run.best.completed_patrols == sum(
                t is not None for t in prediction(walk(layout),config.deadline))
            rows.append(dict(method=method,seed=seed,start=start,best=layout,walk=walk(layout),
                             completed=run.best.completed_patrols,evaluations=len(run.evaluated),
                             queue=run.best.queue_wait_total))
    save_rows(output,"searches.jsonl",rows)


def placements(output):
    selection = sampled(42)
    validation = sampled(101,selection)
    records, maps, games = [], {}, []
    for name in GATES:
        walk, winners, hist = landscape(name)
        best = min(hist)
        config = campus(name,strategy=False,deadline=31)
        baseline = [verify_layout(config, layout, walk(layout)) for layout in selection]
        games.extend(r | {"phase":"selection"} for r in baseline)
        opt = verify_layout(config,winners[0],best)
        score = (median(opt["completed"]-r["completed"] for r in baseline),
                 median(r["walk"]-best for r in baseline))
        records.append(dict(map=name,hist=hist,optimum=best,winners=winners,score=score))
        maps[name] = (score,walk,winners)
    selected = max(maps, key=lambda name: maps[name][0])
    _, walk, winners = maps[selected]
    start = sorted(selection,key=lambda s:(walk(s),s))[10]
    winner = min(winners,key=lambda s:(sum(a!=b for a,b in zip(start,s)),s))
    neighbors = [start[:i]+(site,)+start[i+1:] for i in range(6) for site in SITES if site not in start]
    neighbor = min(neighbors,key=lambda s:(walk(s),s))
    for deadline in (28,31,34):
        config = campus(selected,strategy=False,deadline=deadline)
        for layout in validation:
            games.append(verify_layout(config,layout,walk(layout)) | {"phase":"validation"})
        for label,layout in (("initial",start),("single_move",neighbor),("global",winner)):
            games.append(verify_layout(config,layout,walk(layout)) | {"phase":label})
    config = replace(campus(selected,strategy=False,deadline=31),bases=chain(start,CHAIN_TIMES))
    compare_searches(config,start,walk,walk(winner),output)
    save_rows(output,"landscapes.jsonl",records)
    save_rows(output,"layout_games.jsonl",games)
    print("placements:",selected, start,neighbor,winner,flush=True)


def scale(output):
    rows = []
    for n,side in ((4,5),(6,6),(8,8)):
        sites = tuple(f"{x},{y}" for y in range(side) for x in range(side) if (x,y)!=(0,2))
        layout = Random(71).sample(sites,n)
        for patrols in (4,6,10):
            c = grid(f"load_{side}",side,side,chain(layout,(2,)*n),patrols,200)
            for repeat in range(5):
                row,_ = play(c,"nearest",None)
                assert row["completed"] == patrols
                rows.append(row | dict(repeat=repeat,nodes=side**2,bases=n,patrols=patrols))
    save_rows(output,"load.jsonl",rows)


def sensitivity(output):
    """Post-selection check of the MCTS budget and number of competing patrols."""
    original = campus("central", strategy=True, deadline=30)
    rows = []
    for patrols in (4, 6, 10):
        config = replace(original, patrol_ids=tuple(f"P{i:02}" for i in range(1, patrols+1)))
        for budget in (4, 16, 100):
            for seed in range(200, 204):
                row, _ = play(config, "mcts", seed, iterations=budget)
                rows.append(row | {"patrols": patrols})
    save_rows(output, "sensitivity.jsonl", rows)


def crossover(output):
    """Same game for both questions. Choose one move under greedy before testing transfer."""
    original = campus("central", strategy=True, deadline=30)
    candidates = [evaluate_placement(original)]
    for i, base in enumerate(original.bases):
        for site in SITES:
            if site in POLICY_LAYOUT:
                continue
            bases = list(original.bases)
            bases[i] = replace(base, node_id=site)
            candidates.append(evaluate_placement(replace(original, bases=tuple(bases))))
    assert len(candidates) == 37
    chosen = min(candidates, key=lambda r:r.ranking_key)
    save_rows(output, "one_move.jsonl", [
        dict(layout=r.base_nodes, completed=r.completed_patrols, finish_total=r.capped_finish_total,
             queue=r.queue_wait_total, selected=r is chosen) for r in candidates])
    rows = []
    for label, config in (("initial",original),("one_move",chosen.config)):
        for policy,seeds in (("nearest",[None]), ("random",range(300,428)), ("mcts",range(300,312))):
            for seed in seeds:
                row,_ = play(config,policy,seed)
                rows.append(row | {"layout":label})
    save_rows(output, "crossover.jsonl", rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=("policies","placements","scale","sensitivity","crossover","all"),default="all",nargs="?")
    parser.add_argument("--output",type=Path,default=Path("results/campus_v1"))
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for function in (policies,placements,scale,sensitivity,crossover):
        if args.phase in (function.__name__,"all"):
            function(args.output)
