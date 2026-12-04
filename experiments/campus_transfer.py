"""Explore all tied greedy-optimal one-move layouts, then validate one choice."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
from statistics import mean

from campus import campus, play
from scout_ai.evaluate_passi import save_rows


def compare(config, layout, phase, rows):
    start = 300 if phase == "selection" else 700
    means = []
    for policy, count in (("nearest",1), ("random",128 if phase=="selection" else 256),
                          ("mcts",6 if phase=="selection" else 16)):
        block = []
        for seed in ([None] if policy=="nearest" else range(start, start+count)):
            row,_ = play(config, policy, seed)
            rows.append(row | {"layout":layout, "phase":phase})
            block.append(row["completed"])
        means.append(mean(block))
    return min(means),mean(means)


def main(directory):
    candidates = [json.loads(line) for line in (directory/"one_move.jsonl").read_text().splitlines()]
    def key(row):
        return -row["completed"],row["finish_total"],row["queue"]
    best = min(map(key,candidates))
    original = campus("central", strategy=True, deadline=30)
    rows, scored = [], []
    for row in candidates:
        if key(row) != best:
            continue
        layout = tuple(site for _,site in row["layout"])
        config = replace(original,bases=tuple(replace(b,node_id=s) for b,s in zip(original.bases,layout,strict=True)))
        score = compare(config,layout,"selection",rows)
        scored.append((score,layout,config))
        print(layout,score,flush=True)
    _,chosen,config = min(scored,key=lambda item:(-item[0][0],-item[0][1],item[1]))
    compare(original,tuple(b.node_id for b in original.bases),"validation",rows)
    compare(config,chosen,"validation",rows)
    save_rows(directory,"transfer.jsonl",rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("results/campus_v1"))
    main(parser.parse_args().output)
