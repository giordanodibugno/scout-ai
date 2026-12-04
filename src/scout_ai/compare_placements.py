"""Reproduce the placement experiments described in BOOK sections 47 and 48."""

from scout_ai.optimization import (
    GRID_V1_CANDIDATE_SITES, rank_placements, search_annealing, search_local, search_random,
)
from scout_ai.scenarios import grid_v1


def main() -> None:
    sites = GRID_V1_CANDIDATE_SITES
    reference = rank_placements(grid_v1(), sites)
    optimum = reference[0].ranking_key[:3]  # All layouts tied on the three criteria count.
    budget = 10
    seeds = range(20)
    local_hits = local_games = random_hits = random_games = matched_hits = 0
    for start in reference:
        local = search_local(start.config, sites, max_evaluations=budget)
        local_hits += local.best.ranking_key[:3] == optimum
        local_games += local.evaluations
        for seed in seeds:
            sample = search_random(start.config, sites, max_evaluations=budget, seed=seed)
            random_hits += sample.best.ranking_key[:3] == optimum
            random_games += len(sample.evaluated)
            # Reuse the prefix to compare at the exact cost of the local run.
            matched_hits += any(row.ranking_key[:3] == optimum
                                for row in sample.evaluated[:local.evaluations])

    starts = len(reference)
    trials = starts * len(seeds)
    print(f"grid_v1, greedy, budget {budget}, {starts} partenze, semi da 0 a 19")
    print(f"Locale: ottimo {local_hits}/{starts}, partite {local_games}, media {local_games/starts:.2f}")
    print(f"Casuale: ottimo {random_hits}/{trials}, partite {random_games}, media {random_games/trials:.2f}")
    print(f"Casuale al costo effettivo della locale per partenza: ottimo {matched_hits}/{trials}")

    trap = next(row.config for row in reference
                if row.base_nodes == (("A", "N2"), ("B", "N8"), ("F", "N4")))
    local = search_local(trap, sites, max_evaluations=budget)
    annealing_hits = matched_random_hits = games = proposals = 0
    for seed in seeds:
        result = search_annealing(trap, sites, seed=seed, max_evaluations=budget,
                                  initial_temperature=40, cooling_rate=0.9, max_proposals=40)
        spent = len(result.evaluated)
        sample = search_random(trap, sites, seed=seed, max_evaluations=spent)
        annealing_hits += result.best.ranking_key[:3] == optimum
        matched_random_hits += sample.best.ranking_key[:3] == optimum
        games += spent
        proposals += result.proposals
    print(f"Partenza A=N2, B=N8, F=N4. Locale: {local.best.capped_finish_total} minuti "
          f"con {local.evaluations} partite.")
    print(f"Annealing: ottimo {annealing_hits}/{len(seeds)}, {games} partite, "
          f"{proposals} proposte. Casuale a pari costo per seme: {matched_random_hits}/{len(seeds)}.")


if __name__ == "__main__":
    main()
