"""Independent checks of the campus archives, including representative replays."""

import argparse
from collections import Counter
import json
from math import perm
from pathlib import Path

from campus import GATES, campus, play, prediction


def check(directory):
    def read(name):
        return [json.loads(line) for line in (directory/(name+".jsonl")).read_text().splitlines()]

    games = read("policies")
    assert len(games) == 3*37 + 3*141
    for name in GATES:
        orders = read("orders_"+name)
        assert len({tuple(r["orders"]) for r in orders}) == len(orders) == 4096
        feasible = {(tuple(r["finishes"]),r["queue"]) for r in orders}
        for row in games:
            if row["map"] == name and row["deadline"] == 30:
                assert (tuple(row["finishes"]), row["queue"]) in feasible

    for row in read("landscapes"):
        assert sum(row["hist"].values()) == perm(12,6)
        assert row["hist"][str(row["optimum"])] == len(row["winners"])
    for row in read("layout_games"):
        assert row["finishes"] == prediction(row["walk"],row["deadline"])
    for row in read("load"):
        assert row["completed"] == row["patrols"]
    searches = read("searches")
    assert len(searches)==9 and all(1 <= r["evaluations"] <= 70 for r in searches)
    assert len(read("sensitivity"))==36

    for row in games:
        if (row["phase"],row["deadline"]) == ("validation",30) and row["seed"] in (None,100):
            replay,_ = play(campus(row["map"],strategy=True,deadline=30),row["policy"],row["seed"])
            assert all(replay[k]==v for k,v in row.items() if k not in ("phase","seconds"))

    neighbors = read("one_move")
    assert len({tuple(map(tuple,r["layout"])) for r in neighbors}) == len(neighbors) == 37
    transfer = read("transfer")
    observed = Counter(tuple(r["layout"]) for r in transfer if r["phase"]=="selection")
    best = min((-r["completed"],r["finish_total"],r["queue"]) for r in neighbors)
    tied = {tuple(s for _,s in r["layout"]) for r in neighbors if (-r["completed"],r["finish_total"],r["queue"])==best}
    assert set(observed)==tied and all(v==135 for v in observed.values())
    assert sum(r["phase"]=="validation" for r in transfer)==2*273
    for name, sampled_games in (("move_greedy", [r for r in read("crossover") if r["layout"]=="one_move"]),
                                ("move_transfer", [r for r in transfer if r["phase"]=="validation" and
                                                   r["layout"]!=[site for _,site in neighbors[0]["layout"]]])):
        exact = read("orders_"+name)
        assert len({tuple(r["orders"]) for r in exact}) == len(exact) == 4096
        feasible = {(tuple(r["finishes"]),r["queue"]) for r in exact}
        assert all((tuple(r["finishes"]),r["queue"]) in feasible for r in sampled_games)
    print("Verificati registri, ordini, collocazioni e replay.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("results/campus_v1"))
    check(parser.parse_args().output)
