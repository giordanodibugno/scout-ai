"""Reproduce the Passi poster experiments using the production simulator."""

import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

from scout_ai.decisions import (
    choose_greedy_base, choose_nearest_base, choose_queue_aware_base, make_random_selector,
)
from scout_ai.evaluation import evaluate_game
from scout_ai.mcts import run_mcts_game
from scout_ai.optimization import rank_placements, search_annealing, search_local, search_random
from scout_ai.runner import run_game
from scout_ai.scenarios import PASSI_V1_CANDIDATE_SITES, passi_v1


SEEDS = range(20)
GAME_BUDGET = 50
MCTS_ITERATIONS = 100
SITES = PASSI_V1_CANDIDATE_SITES


def save_rows(directory, filename, rows):
    target = directory / filename
    temporary = target.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
                  file=stream)
    temporary.replace(target)


def layout_id(row):
    return "-".join(node for _, node in row.base_nodes)


def placement_record(row):
    return {"layout": layout_id(row), "completed": row.completed_patrols,
            "finish_total": row.capped_finish_total, "queue": row.queue_wait_total,
            "finishes": dict(row.finish_times)}


def placement_searches(config, reference):
    for method in ("local", "random", "annealing"):
        for seed in ([None] if method == "local" else SEEDS):
            if method == "local":
                result = search_local(config, SITES, max_evaluations=GAME_BUDGET)
            elif method == "random":
                result = search_random(config, SITES, max_evaluations=GAME_BUDGET, seed=seed)
            else:
                result = search_annealing(config, SITES, max_evaluations=GAME_BUDGET, seed=seed,
                                          initial_temperature=40, cooling_rate=0.9, max_proposals=200)
            visited = [layout_id(row) for row in result.evaluated]
            assert len(set(visited)) == len(visited) <= GAME_BUDGET
            assert all(reference[layout_id(row)].ranking_key == row.ranking_key
                       for row in result.evaluated)
            best = result.best
            assert best.ranking_key[:3] == min(row.ranking_key[:3] for row in result.evaluated)
            yield {"method": method, "seed": seed, **placement_record(best),
                   "evaluations": len(visited), "visited": visited,
                   "stop": result.stop_reason if method == "local" else None,
                   "proposals": result.proposals if method == "annealing" else None}


def policy_game(config, policy, seed, *, on_turn=None):
    simulated_steps = []
    observer_seconds = 0.0

    def observe(state):
        nonlocal observer_seconds
        before = perf_counter()
        on_turn(state)
        observer_seconds += perf_counter() - before

    notify = observe if on_turn is not None else None

    def count_search(result):
        simulated_steps.append(result.simulated_steps)

    start = perf_counter()
    if policy == "mcts":
        game = run_mcts_game(config, iterations=MCTS_ITERATIONS, seed=seed, on_decision=count_search,
                             on_turn=notify)
    elif policy == "random":
        game = run_game(config, make_random_selector(seed), on_turn=notify)
    elif policy == "queue":
        game = run_game(config, choose_queue_aware_base, reconsider=choose_queue_aware_base, on_turn=notify)
    elif policy == "nearest":
        game = run_game(config, choose_nearest_base, on_turn=notify)
    elif policy == "greedy":
        game = run_game(config, choose_greedy_base, on_turn=notify)
    else:
        raise ValueError(f"Unknown policy: {policy}")
    elapsed = perf_counter() - start - observer_seconds
    report = evaluate_game(game)
    for patrol in report.patrols:
        observed = patrol.travel_time + patrol.queue_wait_time + patrol.service_time + patrol.voluntary_wait_time
        assert observed == (patrol.finish_time if patrol.finish_time is not None else report.ended_at)
    row = {"policy": policy, "seed": seed, "iterations_per_decision": MCTS_ITERATIONS if policy == "mcts" else None,
           "mcts_decisions": len(simulated_steps), "simulated_steps": sum(simulated_steps),
           "elapsed_seconds": round(elapsed, 6), **asdict(report)}
    return row, game.events


def summary_rows(ranked, games, searches):
    """Aggregate the archived games, keeping tied optima and matched costs."""
    optimum = ranked[0].ranking_key[:3]
    winners = {layout_id(row) for row in ranked if row.ranking_key[:3] == optimum}
    yield {"group": "placements", "optima": sorted(winners),
           "completion_histogram": dict(sorted(Counter(r.completed_patrols for r in ranked).items()))}
    for condition, policy in dict.fromkeys((r["condition"], r["policy"]) for r in games):
        runs = [r for r in games if (r["condition"], r["policy"]) == (condition, policy)]
        finishes = [p["finish_time"] for r in runs for p in r["patrols"] if p["finish_time"] is not None]
        yield {"group": "policy", "condition": condition, "policy": policy, "runs": len(runs),
               "completion_histogram": dict(sorted(Counter(r["completed_patrols"] for r in runs).items())),
               "mean_completed": mean(r["completed_patrols"] for r in runs),
               "mean_queue": mean(r["total_queue_wait_time"] for r in runs),
               "mean_finish_if_completed": mean(finishes) if finishes else None,
               "mean_game_seconds": mean(r["elapsed_seconds"] for r in runs),
               "mean_simulated_steps": mean(r["simulated_steps"] for r in runs)}
    common_cost = {seed: min(r["evaluations"] for r in searches if r["seed"] in (None, seed))
                   for seed in SEEDS}
    yield {"group": "matched_cost_by_seed", "evaluations": common_cost}
    for method in ("local", "random", "annealing"):
        runs = [r for r in searches if r["method"] == method]
        yield {"group": "search", "method": method, "runs": len(runs),
               "hits": sum(r["layout"] in winners for r in runs),
               "mean_evaluations": mean(r["evaluations"] for r in runs),
               "matched_hits_by_seed": {
                   seed: bool(winners.intersection(runs[0 if method == "local" else seed]["visited"][:cost]))
                   for seed, cost in common_cost.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/passi_v1"))
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    initial = passi_v1()
    ranked = rank_placements(initial, SITES)
    reference = {layout_id(row): row for row in ranked}
    assert len(reference) == 504
    save_rows(output, "placements.jsonl", map(placement_record, ranked))
    searches = list(placement_searches(initial, reference))
    save_rows(output, "searches.jsonl", searches)
    print("504 collocazioni e 41 ricerche verificate.", flush=True)
    games = []
    traces = []
    for condition, config in (("initial", initial), ("greedy_optimum", ranked[0].config)):
        layout = "-".join(base.node_id for base in sorted(config.bases, key=lambda b: b.base_id))
        for policy in ("nearest", "greedy", "queue", "random", "mcts"):
            runs = []
            for seed in (SEEDS if policy in ("random", "mcts") else [None]):
                row, events = policy_game(config, policy, seed)
                row.update(condition=condition, layout=layout)
                if policy == "greedy":
                    assert row["completed_patrols"] == reference[layout].completed_patrols
                    assert row["total_queue_wait_time"] == reference[layout].queue_wait_total
                if seed in (None, 0):
                    traces.append({"condition": condition, "layout": layout, "policy": policy,
                                   "seed": seed, "events": [asdict(event) for event in events]})
                runs.append(row)
            games.extend(runs)
            print(condition, policy, dict(sorted(Counter(r["completed_patrols"] for r in runs).items())),
                  flush=True)
    save_rows(output, "games.jsonl", games)
    save_rows(output, "traces.jsonl", traces)
    save_rows(output, "summary.jsonl", summary_rows(ranked, games, searches))


if __name__ == "__main__":
    main()
