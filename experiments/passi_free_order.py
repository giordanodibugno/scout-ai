"""Free-order Passi experiment. See PROTOCOLLO_PASSI_LIBERO.md for the protocol."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import permutations, pairwise
import json
from pathlib import Path
from random import Random
from statistics import mean, median
from unittest.mock import patch

from scout_ai import decisions, runner
from scout_ai.decisions import candidate_bases
from scout_ai.domain import create_initial_state
from scout_ai.evaluate_passi import policy_game, save_rows
from scout_ai.passi_ui import run_settings
from scout_ai.pathfinding import astar_path
from scout_ai.scenarios import PASSI_V1_CANDIDATE_SITES, passi_v1

STAMPS = "ABCDEGH"
INITIAL = dict(zip(STAMPS + "F", ("C3", "C1", "C5", "C4", "C6", "C9", "C2", "C7"), strict=True))


def settings(layout, deadline):
    items = {b: f"timbro_{b}" for b in STAMPS}
    rules = {b: dict(required_items=[], consumed_items=[], reward_items=[token])
             for b, token in items.items()}
    rules["F"] = dict(required_items=list(items.values()), consumed_items=[], reward_items=[])
    return dict(bases=layout, seed=100, deadline=deadline, policies=["nearest", "random", "mcts"],
                editor=dict(items=list(items.values()), starting_items=[], rules=rules, final_prerequisites=[]))


def distance_table():
    config = passi_v1()
    distances = {(a, b): 0 if a == b else float("inf") for a in config.nodes for b in config.nodes}
    for edge in config.edges:
        distances[edge.origin, edge.destination] = distances[edge.destination, edge.origin] = edge.travel_time
    for k in config.nodes:
        for a in config.nodes:
            for b in config.nodes:
                distances[a, b] = min(distances[a, b], distances[a, k] + distances[k, b])
    for a in config.nodes:
        for b in PASSI_V1_CANDIDATE_SITES:
            assert distances[a, b] == astar_path(config, a, b).cost
    return distances


def walking_cost(layout, order, distances):
    route = ["P", *(layout[b] for b in order)]
    return sum(distances[a, b] for a, b in pairwise(route))


def landscape(distances):
    unused, = set(PASSI_V1_CANDIDATE_SITES) - set(INITIAL.values())
    layouts = {"initial": INITIAL}
    layouts.update({b: INITIAL | {b: unused} for b in INITIAL})
    rows = []
    for label, layout in layouts.items():
        costs = sorted((walking_cost(layout, order + ("F",), distances), "".join(order) + "F")
                       for order in permutations(STAMPS))
        assert len(costs) == 5040
        histogram = Counter(c for c, _ in costs)
        rows.append(dict(label=label, layout=layout, minimum=costs[0][0], median=median(c for c,_ in costs),
                         maximum=costs[-1][0], example=costs[0][1], histogram=dict(sorted(histogram.items()))))
    return rows


def run_trial(task, *, cache_paths=True):
    label, layout, limit, policy, seed = task
    config, _, _ = run_settings(settings(layout, limit))
    state = create_initial_state(config)
    assert {b.base_id for b in candidate_bases(state, config.patrol_ids[0])} == set(STAMPS)
    # A single experiment task has one immutable road network. Deep-copied MCTS
    # states have the same roads. Cache full production A* results, including ties.
    @lru_cache(maxsize=None)
    def road(start, goal):
        return astar_path(config, start, goal)

    def lookup(_config, start, goal):
        return road(start, goal)

    path = lookup if cache_paths else astar_path
    with patch.object(runner, "astar_path", path), patch.object(decisions, "astar_path", path):
        report, events = policy_game(config, policy, seed)
    visits = {p: [] for p in config.patrol_ids}
    for event in events:
        if event.kind == "service_completed":
            visits[event.patrol_id].append(event.base_id)
    for p in report["patrols"]:
        order = visits[p["patrol_id"]]
        assert len(set(order)) == len(order)
        if p["finish_time"] is not None:
            assert set(order[:-1]) == set(STAMPS) and order[-1] == "F" and p["service_time"] == 17
        else:
            assert "F" not in order
        p["order"] = "".join(order)
    return dict(label=label, deadline=limit, policy=policy, seed=seed,
                completed=report["completed_patrols"], steps=report["simulated_steps"], patrols=report["patrols"])


def check_optimum(row, distances):
    # Replay the enumerated optimum under the original, uncached runner with one patrol.
    from dataclasses import replace
    from scout_ai.evaluation import evaluate_game
    cfg, _, _ = run_settings(settings(row["layout"], 100))
    cfg = replace(cfg, patrol_ids=("solo",))
    def choose(state, patrol):
        target = row["example"][len(state.patrols[patrol].completed_bases)]
        return next(b for b in candidate_bases(state, patrol) if b.base_id == target)
    solo, = evaluate_game(runner.run_game(cfg, choose)).patrols
    assert solo.finish_time == row["minimum"] + 17 and solo.travel_time == row["minimum"]
    assert solo.queue_wait_time == 0 and walking_cost(row["layout"], row["example"], distances) == solo.travel_time


def geometry_control(chosen, distances):
    # For walking alone a layout is identified by the empty site and the final site.
    # Each eight-site ordered route fixes both, and is counted exactly once.
    costs = {}
    sites = set(PASSI_V1_CANDIDATE_SITES)
    for route in permutations(sorted(sites), 8):
        empty, = sites.difference(route)
        walk = sum(distances[a, b] for a, b in pairwise(("P", *route)))
        costs.setdefault((empty, route[-1]), []).append(walk)
    assert len(costs) == 72 and all(len(values) == 5040 for values in costs.values())
    classes = [dict(empty=empty, final=final, minimum=min(values), median=median(values))
               for (empty, final), values in sorted(costs.items())]
    changes = Counter()
    for order in permutations(STAMPS):
        route = order + ("F",)
        saving = walking_cost(INITIAL, route, distances) - walking_cost(chosen["layout"], route, distances)
        changes[saving] += 1
    return dict(classes=classes, minutes_saved_for_same_order=dict(sorted(changes.items())))


def metrics(row):
    patrols = row["patrols"]
    endings = [p["finish_time"] for p in patrols]
    values = dict(completed=row["completed"], walk=mean(p["travel_time"] for p in patrols),
                  queue=mean(p["queue_wait_time"] for p in patrols),
                  steps=row["steps"])
    if None not in endings:
        values["last"] = max(endings)
    return values


def paired_change(deltas):
    rng = Random(2026)
    result = dict(mean=mean(deltas), lower_count=sum(d < 0 for d in deltas),
                  ties=deltas.count(0), higher_count=sum(d > 0 for d in deltas))
    if len(deltas) > 1:
        draws = sorted(sum(rng.choices(deltas, k=len(deltas))) / len(deltas) for _ in range(10000))
        result["interval95"] = [draws[249], draws[9749]]
    return result


def summarize(rows):
    result = []
    for limit in (55, 100):
        for policy in ("nearest", "random", "mcts"):
            groups = []
            for label in ("initial", "moved"):
                group = [r for r in rows if (r["deadline"],r["policy"],r["label"]) == (limit,policy,label)]
                groups.append(group)
            assert [r["seed"] for r in groups[0]] == [r["seed"] for r in groups[1]]
            data = [[metrics(r) for r in g] for g in groups]
            keys = set.intersection(*(set(m) for g in data for m in g))
            result.append(dict(deadline=limit, policy=policy, n=len(groups[0]),
                               means=[{k:mean(m[k] for m in g) for k in sorted(keys)} for g in data],
                               histograms=[dict(sorted(Counter(r["completed"] for r in g).items())) for g in groups],
                               paired={k:paired_change([b[k]-a[k] for a,b in zip(*data, strict=True)])
                                       for k in sorted(keys) if k != "steps"}))
    return result


def write_json(out, name, data):
    (out / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/passi_free_order"))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    distances = distance_table()
    places = landscape(distances)
    for row in places:
        check_optimum(row, distances)
    chosen = min(places[1:], key=lambda r:(r["minimum"], r["median"], r["label"]))
    write_json(out, "placements.json", places)
    write_json(out, "geometry_control.json", geometry_control(chosen, distances))
    tasks = []
    for label, layout in (("initial", INITIAL), ("moved", chosen["layout"])):
        write_json(out, label + "_editor.json", settings(layout, 55))
        for limit in (55, 100):
            for policy, seeds in [("mcts",range(100,108)), ("nearest",[None]), ("random",range(100,228))]:
                tasks.extend((label,layout,limit,policy,seed) for seed in seeds)
    # Start expensive games first and interleave conditions.
    tasks.sort(key=lambda t:(t[3] != "mcts", t[4] or 0, t[0], t[2]))
    print("Layouts and nine one-patrol replays verified. Selected move:", chosen["label"], flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = []
        for row in pool.map(run_trial, tasks):
            rows.append(row)
            if row["policy"] == "mcts":
                print("MCTS", row["label"], row["deadline"], row["seed"], flush=True)
    for row in rows:
        layout = INITIAL if row["label"] == "initial" else chosen["layout"]
        for p in row["patrols"]:
            if p["finish_time"] is not None:
                assert walking_cost(layout, p["order"], distances) == p["travel_time"]
    save_rows(out, "games.jsonl", rows)
    write_json(out, "summary.json", summarize(rows))
    print("Verified games:", len(rows), flush=True)


if __name__ == "__main__":
    main()
