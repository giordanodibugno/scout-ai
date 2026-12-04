"""Compute durations, base utilization and a report from a closed game's history."""

from dataclasses import dataclass

from scout_ai.domain import EventKind, GameState, GameStatus


@dataclass(frozen=True)
class PatrolMetrics:
    """Minutes actually spent in each activity, with no finish for timeouts."""

    patrol_id: str
    travel_time: int
    queue_wait_time: int
    service_time: int
    voluntary_wait_time: int
    finish_time: int | None


@dataclass(frozen=True)
class BaseMetrics:
    """Actual occupied minutes and their fraction of the game's duration."""

    base_id: str
    busy_time: int
    utilization: float | None


@dataclass(frozen=True)
class GameReport:
    """A report snapshot; incomplete patrols never receive a finish time."""

    status: GameStatus
    ended_at: int
    patrols: tuple[PatrolMetrics, ...]
    bases: tuple[BaseMetrics, ...]
    total_patrols: int
    completed_patrols: int
    completion_fraction: float
    total_queue_wait_time: int
    mean_queue_wait_time: float
    mean_finish_time: float | None
    last_finish_time: int | None
    finish_time_gap: int | None


@dataclass
class _PatrolTotals:
    """Local counters used while reading events; never part of game state."""

    travel_time: int = 0
    queue_wait_time: int = 0
    service_time: int = 0
    voluntary_wait_time: int = 0
    finish_time: int | None = None


def _finished_at(state: GameState) -> int:
    """Require the common evaluation boundary: a game with a known end time."""
    if state.status == GameStatus.RUNNING or state.ended_at is None:
        raise ValueError("Metrics require a finished game with an end time.")
    return state.ended_at


def evaluate_patrols(state: GameState) -> dict[str, PatrolMetrics]:
    """Read a closed game's history once, without modifying the game.

    Requires a complete, coherent history produced by the supported simulator.
    Open journeys, queues and services count only up to ended_at. Wait has
    its specified one-minute duration. Running games are not evaluated here.
    """
    ended_at = _finished_at(state)
    totals = {patrol_id: _PatrolTotals() for patrol_id in state.config.patrol_ids}
    travel_starts: dict[str, int] = {}
    queue_starts: dict[str, int] = {}
    service_starts: dict[str, int] = {}

    for event in state.events:
        patrol_id = event.patrol_id
        if patrol_id is None:
            continue
        patrol = totals[patrol_id]
        match event.kind:
            case EventKind.MOVE_STARTED:
                travel_starts[patrol_id] = event.time
            case EventKind.ARRIVED:
                patrol.travel_time += event.time - travel_starts.pop(patrol_id)
            case EventKind.QUEUE_ENTERED:
                queue_starts[patrol_id] = event.time
            case EventKind.QUEUE_LEFT:
                patrol.queue_wait_time += event.time - queue_starts.pop(patrol_id)
            case EventKind.SERVICE_STARTED:
                patrol.queue_wait_time += event.time - queue_starts.pop(patrol_id)
                service_starts[patrol_id] = event.time
            case EventKind.SERVICE_COMPLETED:
                patrol.service_time += event.time - service_starts.pop(patrol_id)
            case EventKind.WAIT_STARTED:
                patrol.voluntary_wait_time += min(event.time + 1, ended_at) - event.time
            case EventKind.PATROL_COMPLETED:
                patrol.finish_time = event.time

    # At timeout, an activity can have a start but no actual end event.
    for patrol_id, started_at in travel_starts.items():
        totals[patrol_id].travel_time += ended_at - started_at
    for patrol_id, started_at in queue_starts.items():
        totals[patrol_id].queue_wait_time += ended_at - started_at
    for patrol_id, started_at in service_starts.items():
        totals[patrol_id].service_time += ended_at - started_at

    return {
        patrol_id: PatrolMetrics(
            patrol_id=patrol_id,
            travel_time=patrol.travel_time,
            queue_wait_time=patrol.queue_wait_time,
            service_time=patrol.service_time,
            voluntary_wait_time=patrol.voluntary_wait_time,
            finish_time=patrol.finish_time,
        )
        for patrol_id, patrol in totals.items()
    }


def evaluate_bases(state: GameState) -> dict[str, BaseMetrics]:
    """Measure capacity-one services, clipping unfinished work at game closure.

    Requires complete, coherent simulator events. Queueing does not occupy a
    base. Utilization uses actual elapsed time from zero, not the deadline;
    for zero elapsed time the ratio is undefined and remains None.
    """
    ended_at = _finished_at(state)
    if any(base.capacity != 1 for base in state.config.bases):
        raise NotImplementedError("Base metrics currently support only capacity one.")

    busy_times = {base.base_id: 0 for base in state.config.bases}
    service_starts: dict[str, int] = {}
    for event in state.events:
        if event.kind == EventKind.SERVICE_STARTED:
            service_starts[event.base_id] = event.time
        elif event.kind == EventKind.SERVICE_COMPLETED:
            busy_times[event.base_id] += event.time - service_starts.pop(event.base_id)

    for base_id, started_at in service_starts.items():
        busy_times[base_id] += ended_at - started_at

    return {
        base_id: BaseMetrics(
            base_id=base_id,
            busy_time=busy_time,
            utilization=busy_time / ended_at if ended_at > 0 else None,
        )
        for base_id, busy_time in busy_times.items()
    }


def evaluate_game(state: GameState) -> GameReport:
    """Combine event-based metrics and explicitly account for incomplete patrols.

    Completion means include only finished patrols. The last finish and the
    finish gap are defined only when every patrol finishes. No metric is a
    designer fitness or a ranking rule.
    """
    ended_at = _finished_at(state)
    patrols = tuple(evaluate_patrols(state).values())
    bases = tuple(evaluate_bases(state).values())
    total_patrols = len(patrols)
    if total_patrols == 0:
        raise ValueError("Game reports require at least one patrol.")

    finishes = [patrol.finish_time for patrol in patrols if patrol.finish_time is not None]
    completed_patrols = len(finishes)
    all_completed = completed_patrols == total_patrols
    total_queue_wait_time = sum(patrol.queue_wait_time for patrol in patrols)

    return GameReport(
        status=state.status,
        ended_at=ended_at,
        patrols=patrols,
        bases=bases,
        total_patrols=total_patrols,
        completed_patrols=completed_patrols,
        completion_fraction=completed_patrols / total_patrols,
        total_queue_wait_time=total_queue_wait_time,
        mean_queue_wait_time=total_queue_wait_time / total_patrols,
        mean_finish_time=sum(finishes) / completed_patrols if finishes else None,
        last_finish_time=max(finishes) if all_completed else None,
        finish_time_gap=max(finishes) - min(finishes) if all_completed else None,
    )
