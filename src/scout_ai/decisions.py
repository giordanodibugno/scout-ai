"""Candidate destinations and patrol policies."""

from collections.abc import Callable, Iterator
from random import Random

from scout_ai.domain import BaseConfig, GameState, GameStatus
from scout_ai.pathfinding import astar_path
from scout_ai.rules import check_base_requirements
from scout_ai.simulator import ready_patrol_ids


def candidate_bases(state: GameState, patrol_id: str) -> tuple[BaseConfig, ...]:
    """Return eligible, reachable destinations sorted by base ID, without effects.

    Requires explicit entry: road paths may pass through any base node.
    Unknown patrols or automatic entry raise ValueError. A known patrol that
    cannot decide now has no candidates, including after game closure.

    Occupied bases remain candidates. Queue delays, service duration and the
    time needed to finish before the deadline are not selection filters here.
    Being a candidate does not authorize EnterBase from a different node.
    """
    if state.config.automatic_base_entry:
        raise ValueError("Candidate destinations require explicit base entry.")
    if patrol_id not in state.patrols:
        raise ValueError(f"Unknown patrol: {patrol_id}.")
    if patrol_id not in ready_patrol_ids(state):
        return ()

    return tuple(base for base, _ in _reachable_base_costs(state, patrol_id))


def _reachable_base_costs(state: GameState, patrol_id: str) -> Iterator[tuple[BaseConfig, int]]:
    """Eligible destinations and travel times from the patrol's current road node."""
    patrol = state.patrols[patrol_id]
    for base in sorted(state.config.bases, key=lambda base: base.base_id):
        try:
            check_base_requirements(patrol, base)
        except ValueError:
            continue
        path = astar_path(state.config, patrol.location, base.node_id)
        if path is not None:
            yield base, path.cost


def _visible_wait(state: GameState, patrol_id: str, base: BaseConfig) -> int:
    """Minutes ahead at a local capacity-one base. Use zero as the remote estimate."""
    if state.patrols[patrol_id].location != base.node_id:
        # A patrol can count the queue only once it reaches the site.
        # Zero here represents an unknown queue omitted from the score.
        return 0
    line = state.bases[base.base_id]
    ahead = line.queue.index(patrol_id) if patrol_id in line.queue else len(line.queue)
    remaining = 0
    if line.occupant is not None:
        # Model assumption: the local leader can announce the remaining minutes.
        end = state.patrols[line.occupant].service_end_time
        if end is None:
            raise ValueError("An active service needs an end time.")
        remaining = end - state.time
    return remaining + ahead * base.duration


def choose_queue_aware_base(
    state: GameState, patrol_id: str, current: BaseConfig | None = None,
) -> BaseConfig | None:
    """Choose the earliest estimated next completion, retaining the current base on ties.

    The runner supplies current on arrival and while queued. Only local lines
    and the local residual service time are observed. All service durations are known.
    """
    if state.config.automatic_base_entry or patrol_id not in state.patrols:
        raise ValueError("Queue-aware choices require explicit entry and a known patrol.")
    if patrol_id not in ready_patrol_ids(state):
        if (state.status != GameStatus.RUNNING or state.time >= state.config.deadline
                or current is None or patrol_id not in state.bases[current.base_id].queue):
            return None
    best_base = None
    best_score = None
    for base, travel in _reachable_base_costs(state, patrol_id):
        # Historical experiment: compare staying (including the visible wait)
        # with walking to another eligible base and completing its service.
        minutes = travel + _visible_wait(state, patrol_id, base) + base.duration
        score = (minutes, base != current, base.base_id)
        if best_score is None or score < best_score:
            best_score = score
            best_base = base
    return best_base


def make_random_selector(seed: int) -> Callable[[GameState, str], BaseConfig | None]:
    """Create one reproducible stream of uniform destination choices per game."""
    rng = Random(seed)

    def choose(state: GameState, patrol_id: str) -> BaseConfig | None:
        candidates = candidate_bases(state, patrol_id)
        return rng.choice(candidates) if candidates else None

    return choose


def choose_greedy_base(state: GameState, patrol_id: str) -> BaseConfig | None:
    """Minimize shortest travel time plus service duration, then base ID.

    Return None when the patrol has no candidates. Share candidate_bases'
    readiness and validation rules. Ignore queue delays, future services and
    completion before the deadline; do not move or remember a destination.
    """
    return _choose_base(state, patrol_id, include_service_duration=True)


def choose_nearest_base(state: GameState, patrol_id: str) -> BaseConfig | None:
    """Minimize shortest travel time, then base ID, ignoring service durations.

    Share candidate_bases' validation and return None without candidates.
    This criterion ignores durations; its state input is not yet restricted
    to a patrol's allowed observations. Do not move or remember a destination.
    """
    return _choose_base(state, patrol_id, include_service_duration=False)


def _choose_base(
    state: GameState, patrol_id: str, *, include_service_duration: bool,
) -> BaseConfig | None:
    """Compare the same candidates and paths under the selected time criterion."""
    candidates = candidate_bases(state, patrol_id)
    best_base = None
    best_score: tuple[int, str] | None = None
    for base in candidates:
        path = astar_path(state.config, state.patrols[patrol_id].location, base.node_id)
        if path is None:
            continue
        service_time = base.duration if include_service_duration else 0
        score = (path.cost + service_time, base.base_id)
        if best_score is None or score < best_score:
            best_base = base
            best_score = score
    return best_base
