"""Enumerate and evaluate base placements on a fixed, coordinated road map."""

from dataclasses import dataclass, replace
from itertools import permutations
from math import exp, isfinite, perm
from random import Random

from scout_ai.decisions import choose_greedy_base
from scout_ai.domain import GameConfig
from scout_ai.evaluation import evaluate_game
from scout_ai.runner import run_game


GRID_V1_CANDIDATE_SITES = ("N2", "N4", "N6", "N8")


@dataclass(frozen=True)
class PlacementEvaluation:
    """One complete greedy game, with the placement kept for reproduction."""

    config: GameConfig
    base_nodes: tuple[tuple[str, str], ...]
    completed_patrols: int
    capped_finish_total: int
    queue_wait_total: int
    finish_times: tuple[tuple[str, int | None], ...]

    @property
    def ranking_key(self) -> tuple[int, int, int, tuple[tuple[str, str], ...]]:
        return (-self.completed_patrols, self.capped_finish_total,
                self.queue_wait_total, self.base_nodes)


def enumerate_placements(config: GameConfig, site_ids: tuple[str, ...]) -> tuple[GameConfig, ...]:
    """Keep the road network and rules fixed while assigning distinct sites to bases."""
    _validate_sites(config, site_ids)
    return tuple(
        replace(config, bases=tuple(replace(base, node_id=node_id)
                                    for base, node_id in zip(config.bases, assignment)))
        for assignment in permutations(sorted(site_ids), len(config.bases))
    )


def _validate_sites(config: GameConfig, site_ids: tuple[str, ...]) -> None:
    """Check the fixed road map and the preselected candidate coordinates."""
    if config.automatic_base_entry:
        raise ValueError("Placement evaluation requires explicit base entry.")
    base_ids = tuple(base.base_id for base in config.bases)
    if len(set(base_ids)) != len(base_ids):
        raise ValueError("Base IDs must be unique.")
    if len(site_ids) <= len(base_ids) or len(set(site_ids)) != len(site_ids):
        raise ValueError("Provide distinct candidate sites, more numerous than bases.")
    positions = {position.node_id for position in config.node_positions}
    if positions != set(config.nodes) or len(config.node_positions) != len(config.nodes):
        raise ValueError("Every road node needs exactly one coordinate.")
    if not set(site_ids).issubset(positions):
        raise ValueError("Candidate sites must be road nodes with coordinates.")


def evaluate_placement(config: GameConfig) -> PlacementEvaluation:
    """Rank mission count first, then capped finishes, then queue waiting."""
    report = evaluate_game(run_game(config, choose_greedy_base))
    finishes = tuple((patrol.patrol_id, patrol.finish_time) for patrol in report.patrols)
    return PlacementEvaluation(
        config=config,
        base_nodes=tuple(sorted((base.base_id, base.node_id) for base in config.bases)),
        completed_patrols=report.completed_patrols,
        capped_finish_total=sum(time if time is not None else config.deadline + 1
                                for _, time in finishes),
        queue_wait_total=report.total_queue_wait_time,
        finish_times=finishes,
    )


def rank_placements(config: GameConfig, site_ids: tuple[str, ...]) -> tuple[PlacementEvaluation, ...]:
    """Exhaustive reference for a small, fixed list of candidate sites."""
    return tuple(sorted((evaluate_placement(placed)
                         for placed in enumerate_placements(config, site_ids)),
                        key=lambda result: result.ranking_key))


@dataclass(frozen=True)
class LocalSearchResult:
    """Best strict-improvement path and games actually evaluated."""

    history: tuple[PlacementEvaluation, ...]
    evaluated: tuple[PlacementEvaluation, ...]
    stop_reason: str

    @property
    def best(self) -> PlacementEvaluation:
        return self.history[-1]

    @property
    def evaluations(self) -> int:
        return len(self.evaluated)


def _validate_search(config: GameConfig, site_ids: tuple[str, ...],
                     max_evaluations: int) -> tuple[str, ...]:
    if type(max_evaluations) is not int or max_evaluations < 1:
        raise ValueError("The evaluation budget must be a positive integer.")
    _validate_sites(config, site_ids)
    occupied = tuple(base.node_id for base in config.bases)
    if len(set(occupied)) != len(occupied) or not set(occupied).issubset(site_ids):
        raise ValueError("Starting bases must occupy distinct candidate sites.")
    return occupied


def _relocate(config: GameConfig, moving_index: int, site: str) -> GameConfig:
    bases = list(config.bases)
    bases[moving_index] = replace(bases[moving_index], node_id=site)
    return replace(config, bases=tuple(bases))


def search_local(
    config: GameConfig, site_ids: tuple[str, ...], *, max_evaluations: int = 10,
) -> LocalSearchResult:
    """Move one base to a free site, choosing the best strictly improving neighbor.

    The budget includes the starting game. A whole neighborhood must fit before
    evaluation, and repeated placements reuse their earlier game result.
    """
    occupied = _validate_search(config, site_ids, max_evaluations)

    initial = evaluate_placement(config)
    history = [initial]
    cache = {occupied: initial}
    while True:
        current = history[-1]
        free_sites = sorted(set(site_ids) - {base.node_id for base in current.config.bases})
        neighbors = [
            _relocate(current.config, moving_index, site)
            for moving_index in range(len(current.config.bases))
            for site in free_sites
        ]
        missing = [neighbor for neighbor in neighbors
                   if tuple(base.node_id for base in neighbor.bases) not in cache]
        if len(cache) + len(missing) > max_evaluations:
            return LocalSearchResult(tuple(history), tuple(cache.values()), "budget")
        for neighbor in missing:
            key = tuple(base.node_id for base in neighbor.bases)
            cache[key] = evaluate_placement(neighbor)
        candidate = min((cache[tuple(base.node_id for base in neighbor.bases)]
                         for neighbor in neighbors), key=lambda item: item.ranking_key)
        if candidate.ranking_key[:3] >= current.ranking_key[:3]:
            return LocalSearchResult(tuple(history), tuple(cache.values()), "local_optimum")
        history.append(candidate)


@dataclass(frozen=True)
class RandomSearchResult:
    evaluated: tuple[PlacementEvaluation, ...]

    @property
    def best(self) -> PlacementEvaluation:
        return min(self.evaluated, key=lambda item: item.ranking_key)


def search_random(
    config: GameConfig, site_ids: tuple[str, ...], *, max_evaluations: int = 10, seed: int = 0,
) -> RandomSearchResult:
    """Evaluate the start, then draw distinct uniform placements up to the budget."""
    start = _validate_search(config, site_ids, max_evaluations)
    evaluated = [evaluate_placement(config)]
    seen = {start}
    sites = sorted(site_ids)
    limit = min(max_evaluations, perm(len(sites), len(start)))
    rng = Random(seed)
    while len(evaluated) < limit:
        assignment = tuple(rng.sample(sites, len(start)))
        if assignment in seen:
            continue
        seen.add(assignment)
        bases = tuple(replace(base, node_id=site) for base, site in zip(config.bases, assignment))
        evaluated.append(evaluate_placement(replace(config, bases=bases)))
    return RandomSearchResult(tuple(evaluated))


def placement_energy(result: PlacementEvaluation) -> float:
    """Encode the three ranking criteria in capped-finish minute units."""
    patrols = len(result.config.patrol_ids)
    deadline = result.config.deadline
    missed = patrols - result.completed_patrols
    max_finish_total = patrols * (deadline + 1)
    max_queue_total = patrols * deadline
    return (missed * (max_finish_total + 1) + result.capped_finish_total
            + result.queue_wait_total / (max_queue_total + 1))


@dataclass(frozen=True)
class AnnealingResult:
    history: tuple[PlacementEvaluation, ...]  # Start followed by accepted moves.
    evaluated: tuple[PlacementEvaluation, ...]  # Distinct simulated games.
    proposals: int

    @property
    def best(self) -> PlacementEvaluation:
        return min(self.evaluated, key=lambda item: item.ranking_key)


def search_annealing(
    config: GameConfig, site_ids: tuple[str, ...], *, max_evaluations: int = 10,
    seed: int = 0, initial_temperature: float = 40.0, cooling_rate: float = 0.9,
    max_proposals: int = 40,
) -> AnnealingResult:
    """Sample single-base moves, cooling even after rejected or cached proposals."""
    occupied = _validate_search(config, site_ids, max_evaluations)
    if not isfinite(initial_temperature) or initial_temperature <= 0:
        raise ValueError("Initial temperature must be finite and positive.")
    if not 0 < cooling_rate < 1:
        raise ValueError("Cooling rate must be strictly between zero and one.")
    if type(max_proposals) is not int or max_proposals < 1:
        raise ValueError("The proposal budget must be a positive integer.")

    rng = Random(seed)
    current = evaluate_placement(config)
    current_energy = placement_energy(current)
    cache = {occupied: current}
    history = [current]
    temperature = initial_temperature
    proposals = 0
    sites = sorted(site_ids)
    game_limit = min(max_evaluations, perm(len(sites), len(occupied)))
    while len(cache) < game_limit and proposals < max_proposals:
        moving_index = rng.randrange(len(occupied))
        site = rng.choice([site for site in sites if site not in occupied])
        assignment = occupied[:moving_index] + (site,) + occupied[moving_index + 1:]
        if assignment not in cache:
            cache[assignment] = evaluate_placement(_relocate(current.config, moving_index, site))
        candidate = cache[assignment]
        energy = placement_energy(candidate)
        delta = energy - current_energy
        if delta <= 0 or (temperature > 0 and rng.random() < exp(-delta / temperature)):
            current = candidate
            current_energy = energy
            occupied = assignment
            history.append(current)
        proposals += 1
        temperature *= cooling_rate
    return AnnealingResult(tuple(history), tuple(cache.values()), proposals)
