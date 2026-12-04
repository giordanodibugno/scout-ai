"""Audit the study against hand calculations, archived data and an optional replica."""

import argparse
from pathlib import Path

from study_tables import group, read


def verify(directory, replica):
    orders = read(directory, "orders.jsonl")
    indexed = {(r["condition"],r["order"]): r for r in orders}
    # Add the three shortest travel legs and seven minutes of service.
    finishes = {"corridor_A": {"A": 1+5+6+7, "B": 4+5+1+7},
                "corridor_B": {"A": 1+5+1+7, "B": 4+5+6+7}}
    for name, cases in finishes.items():
        for first, finish in cases.items():
            row = indexed[name,first]
            assert row["completed"] == int(finish <= 17)
            assert row["finish_total"] == min(finish,18) and row["queue"] == 0
    assert len(indexed) == len(orders) == 85
    games = read(directory,"policy_games.jsonl")
    for (name,policy), block in group(games,"condition","policy").items():
        expected = {"nearest": [None], "random": list(range(256)), "mcts": list(range(48))}
        assert [r["seed"] for r in block] == expected[policy]
        for r in block:
            if name != "detour":
                witness = indexed[name,r["order"]]
                assert all(r[k] == witness[k] for k in ("completed","travel","queue","finish_total"))
    legacy = Path(__file__).resolve().parents[1] / "results" / "passi_v1"
    reference = {r["layout"]:r for r in read(legacy,"placements.jsonl")}
    for r in read(directory,"layouts.jsonl"):
        if r["deadline"] == 20:
            assert {k:v for k,v in r.items() if k != "deadline"} == reference[r["layout"]]
    prior = {(r["policy"],r["seed"]):r for r in read(legacy,"games.jsonl") if r["condition"]=="initial"}
    for r in games:
        key = (r["policy"],r["seed"])
        if r["condition"]=="passi_20" and key in prior:
            old = prior[key]
            assert r["patrols"] == old["patrols"] and r["steps"] == old["simulated_steps"]
    if replica:
        for name in ("policy_games","policy_summary","orders","traces","layouts","layout_orders","searches"):
            original, rerun = (read(d,name+".jsonl") for d in (directory,replica))
            if name == "policy_games":
                for row in original + rerun:
                    row.pop("elapsed_seconds")
            assert original == rerun, name
    print("Verifica completata.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("results/studio_v1"))
    parser.add_argument("--replica", type=Path)
    args = parser.parse_args()
    verify(args.directory, args.replica)
