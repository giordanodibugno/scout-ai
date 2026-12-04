"""Exact random-policy reference at minute 30, conditional on both choices."""

import argparse
from dataclasses import replace
from itertools import product
import json
from pathlib import Path

from campus import GATES, campus
from scout_ai.evaluate_passi import save_rows
from scout_ai.evaluation import evaluate_game
from scout_ai.runner import run_game


def enumerate_orders(config):
    bases = {b.base_id: b for b in config.bases}
    for orders in product(("AC", "AD", "BC", "BD"), repeat=len(config.patrol_ids)):
        assignment = dict(zip(config.patrol_ids, orders, strict=True))

        def select(state, patrol_id):
            order = assignment[patrol_id] + "EF"
            completed = state.patrols[patrol_id].completed_bases
            return bases[next(b for b in order if b not in completed)]

        report = evaluate_game(run_game(config, select))
        yield dict(map=config.scenario_id, orders=orders, completed=report.completed_patrols,
                   queue=report.total_queue_wait_time,
                   finishes=[p.finish_time for p in report.patrols])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/campus_v1"))
    parser.add_argument("--transfer", action="store_true",
                        help="Enumerate both selected one-move layouts instead of the three original maps.")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    configs = {name:campus(name, strategy=True, deadline=30) for name in GATES}
    if args.transfer:
        original = configs["central"]
        original_sites = [b.node_id for b in original.bases]
        moves = map(json.loads, (args.output/"one_move.jsonl").read_text().splitlines())
        greedy_layout = next([site for _,site in r["layout"]] for r in moves if r["selected"])
        transfers = map(json.loads, (args.output/"transfer.jsonl").read_text().splitlines())
        robust_layout = next(r["layout"] for r in transfers if r["phase"]=="validation" and r["layout"]!=original_sites)
        configs = {name:replace(original, bases=tuple(replace(b,node_id=s) for b,s in zip(original.bases,sites,strict=True)))
                   for name,sites in (("move_greedy",greedy_layout), ("move_transfer",robust_layout))}
    for name,config in configs.items():
        rows = list(enumerate_orders(config))
        assert len(rows) == 4**6
        save_rows(args.output, f"orders_{name}.jsonl", rows)
        print(name, "verified", flush=True)
