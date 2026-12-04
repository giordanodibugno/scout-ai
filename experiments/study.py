"""Controlled policy and placement experiments with the production simulator."""

import argparse
from collections import Counter
from dataclasses import asdict, replace
from itertools import permutations, product
from math import sqrt
from pathlib import Path
from random import Random
from statistics import mean

from scout_ai.decisions import candidate_bases
from scout_ai.domain import BaseConfig, Edge, EventKind, create_initial_state
from scout_ai.evaluate_passi import layout_id, placement_record, policy_game, save_rows
from scout_ai.evaluation import evaluate_game
from scout_ai.optimization import rank_placements, search_annealing, search_local, search_random
from scout_ai.runner import run_game
from scout_ai.scenarios import PASSI_V1_CANDIDATE_SITES as SITES
from scout_ai.scenarios import explicit_entry_v1, grid_v1, passi_v1


def conditions():
    star = explicit_entry_v1()
    for near in ("B", "A"):
        edges = (Edge("S", "N1", 1), Edge("S", "N2", 4),
                 Edge("N1" if near == "A" else "N2", "N3", 1))
        yield "corridor_" + near, replace(star, patrol_ids=("P1",), edges=edges, deadline=17)
    rules = tuple(replace(base, duration=1 if base.base_id == "F" else 4) for base in star.bases)
    balanced = replace(star, bases=rules, deadline=16)
    yield "star", balanced
    yield "chain", replace(balanced, bases=tuple(
        replace(base, prerequisites=frozenset({"A"})) if base.base_id == "B" else base
        for base in rules))
    yield "grid", grid_v1()
    passi = passi_v1()
    for deadline in (16, 20, 26):
        yield f"passi_{deadline}", replace(passi, deadline=deadline)
    yield "detour", replace(passi, deadline=26, bases=passi.bases + (BaseConfig("D", "C7", 2, 1),))


def exact_orders(config):
    """One game per equiprobable assignment. Check all later choices are forced."""
    state = create_initial_state(config)
    first_options = tuple(b.base_id for b in candidate_bases(state, config.patrol_ids[0]))
    for order in product(first_options, repeat=len(config.patrol_ids)):
        initial = dict(zip(config.patrol_ids, order, strict=True))

        def choose(state, patrol_id):
            options = candidate_bases(state, patrol_id)
            if state.time == 0:
                return next(base for base in options if base.base_id == initial[patrol_id])
            assert len(options) == 1, "Exact enumeration assumes a forced continuation"
            return options[0]

        report = evaluate_game(run_game(config, choose))
        yield {"order": "".join(order), "completed": report.completed_patrols,
               "finish_total": sum(p.finish_time if p.finish_time is not None else config.deadline + 1
                                   for p in report.patrols),
               "queue": report.total_queue_wait_time, "travel": sum(p.travel_time for p in report.patrols)}


def wilson(hits, n):
    z = 1.959963984540054
    p = hits / n
    center = p + z*z / (2*n)
    half = z * sqrt(p*(1-p)/n + z*z/(4*n*n))
    return [(center-half)/(1+z*z/n), (center+half)/(1+z*z/n)]


def policies(output):
    games, orders, summaries, traces = [], [], [], []
    for name, config in conditions():
        exact = {} if name == "detour" else {r["order"]: r for r in exact_orders(config)}
        orders.extend({"condition": name, **r} for r in exact.values())
        for policy, seeds in (("nearest", [None]), ("random", range(256)), ("mcts", range(48))):
            block = []
            for seed in seeds:
                report, events = policy_game(config, policy, seed)
                first = {}
                for e in events:
                    if e.kind == EventKind.QUEUE_ENTERED:
                        first.setdefault(e.patrol_id, e.base_id)
                order = "".join(first[p] for p in config.patrol_ids)
                row = {"condition": name, "policy": policy, "seed": seed, "order": order,
                       "completed": report["completed_patrols"], "queue": report["total_queue_wait_time"],
                       "travel": sum(p["travel_time"] for p in report["patrols"]),
                       "finish_total": sum(p["finish_time"] if p["finish_time"] is not None else config.deadline + 1
                                           for p in report["patrols"]),
                       "patrols": report["patrols"], "steps": report["simulated_steps"],
                       "optional_services": sum(e.kind == EventKind.SERVICE_STARTED and e.base_id == "D"
                                                for e in events),
                       "searches": report["mcts_decisions"], "elapsed_seconds": report["elapsed_seconds"]}
                if exact:
                    assert all(row[k] == exact[order][k] for k in ("completed","queue","travel","finish_total"))
                if seed in (None, 0):
                    traces.append({"condition": name, "policy": policy, "seed": seed,
                                   "events": [asdict(e) for e in events]})
                block.append(row)
            n = len(block)
            all_done = sum(r["completed"] == len(config.patrol_ids) for r in block)
            summaries.append({"condition": name, "policy": policy, "games": n,
                              **{k: mean(r[k] for r in block) for k in ("completed","travel","queue","steps","finish_total")},
                              "hist": dict(sorted(Counter(r["completed"] for r in block).items())),
                              "all_done": all_done, "all_done_wilson": wilson(all_done,n) if n > 1 else None})
            games.extend(block)
        print(name, "verified", flush=True)
    save_rows(output, "policy_games.jsonl", games)
    save_rows(output, "policy_summary.jsonl", summaries)
    save_rows(output, "orders.jsonl", orders)
    save_rows(output, "traces.jsonl", traces)


def placements(output):
    names = ["-".join(s) for s in permutations(sorted(SITES), 3)]
    initial = "C5-C8-C6"
    starts = [initial, *Random(101).sample([s for s in names if s != initial], 3)]
    layouts, searches, exact_layouts = [], [], []
    for deadline in (16, 20, 26):
        ranked = rank_placements(replace(passi_v1(), deadline=deadline), SITES)
        reference = {layout_id(r): r for r in ranked}
        assert sorted(reference) == names
        optimum = ranked[0].ranking_key[:3]
        for r in ranked:
            name = layout_id(r)
            layouts.append({"deadline": deadline, **placement_record(r)})
            if deadline == 20:
                for order in exact_orders(r.config):
                    exact_layouts.append({"layout": name, **order})
        for start in starts:
            config = reference[start].config
            for method in ("local","random","annealing"):
                for seed in ([None] if method == "local" else range(12)):
                    if method == "local":
                        result = search_local(config, SITES, max_evaluations=50)
                    elif method == "random":
                        result = search_random(config, SITES, max_evaluations=50, seed=seed)
                    else:
                        result = search_annealing(config, SITES, max_evaluations=50, seed=seed,
                                                  initial_temperature=40, cooling_rate=0.9, max_proposals=200)
                    visited = [layout_id(r) for r in result.evaluated]
                    assert visited[0] == start and 19 <= len(set(visited)) == len(visited) <= 50
                    assert all(reference[layout_id(r)].ranking_key == r.ranking_key for r in result.evaluated)
                    prefix = min(result.evaluated[:19], key=lambda r: r.ranking_key)
                    best = result.best
                    searches.append({"deadline": deadline, "start": start, "method": method, "seed": seed,
                                     "visited": visited, "cost": len(visited), "best": layout_id(best),
                                     "hit": best.ranking_key[:3] == optimum,
                                     "hit19": prefix.ranking_key[:3] == optimum,
                                     "gap": ranked[0].completed_patrols - best.completed_patrols,
                                     "stop": result.stop_reason if method == "local" else None,
                                     "proposals": result.proposals if method == "annealing" else None})
        print(deadline, "placements and searches verified", flush=True)
    save_rows(output, "layouts.jsonl", layouts)
    save_rows(output, "layout_orders.jsonl", exact_layouts)
    save_rows(output, "searches.jsonl", searches)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("policies","placements","all"), default="all", nargs="?")
    parser.add_argument("--output", type=Path, default=Path("results/studio_v1"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.phase in ("policies","all"):
        policies(args.output)
    if args.phase in ("placements","all"):
        placements(args.output)
