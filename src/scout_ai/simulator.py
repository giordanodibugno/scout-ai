from collections.abc import Mapping

from scout_ai.domain import (
    BaseConfig, EnterBase, EventKind, GameEvent, GameState, GameStatus, LeaveQueue, Move,
    PatrolMode, Travel, Wait,
)
from scout_ai.rules import check_base_requirements


def start_move(state: GameState, patrol_id: str, action: Move) -> None:
    """Validate and start one journey without advancing the game clock."""
    if not isinstance(action, Move):
        raise ValueError("Expected a Move action.")
    prepared = _prepare_action(state, patrol_id, action)
    _apply_action(state, patrol_id, prepared)


def start_wait(state: GameState, patrol_id: str, action: Wait) -> None:
    """Postpone one idle patrol's next decision, keeping the clock fixed."""
    if not isinstance(action, Wait):
        raise ValueError("Expected a Wait action.")
    prepared = _prepare_action(state, patrol_id, action)
    _apply_action(state, patrol_id, prepared)


def start_enter_base(state: GameState, patrol_id: str, action: EnterBase) -> None:
    """Validate and join a base queue, keeping the game clock fixed."""
    if not isinstance(action, EnterBase):
        raise ValueError("Expected an EnterBase action.")
    prepared = _prepare_action(state, patrol_id, action)
    _apply_action(state, patrol_id, prepared)


def _automatic_base_at(state: GameState, node_id: str) -> BaseConfig | None:
    """Find the sole base at a node in scenarios with automatic entry."""
    bases = [base for base in state.config.bases if base.node_id == node_id]
    if len(bases) > 1:
        raise ValueError("Automatic entry requires at most one base at each node.")
    return bases[0] if bases else None


def _prepare_action(
    state: GameState, patrol_id: str, action: Move | Wait | EnterBase,
    *, leaving: str | None = None,
) -> Travel | Wait | EnterBase:
    """Validate an action and calculate its effect without changing state."""
    if state.status != GameStatus.RUNNING:
        raise ValueError("Cannot act after the game has ended.")
    if state.time >= state.config.deadline:
        raise ValueError("Cannot act at or after the deadline.")
    if patrol_id not in state.patrols:
        raise ValueError(f"Unknown patrol: {patrol_id}.")

    patrol = state.patrols[patrol_id]
    if leaving is not None:
        if (state.config.automatic_base_entry or patrol.mode != PatrolMode.QUEUED
                or leaving not in state.bases or patrol_id not in state.bases[leaving].queue):
            raise ValueError("The patrol must be waiting in the named explicit-entry queue.")
        if isinstance(action, EnterBase) and action.base_id == leaving:
            raise ValueError("Rejoining the same queue requires a later decision.")
    elif patrol.mode != PatrolMode.IDLE:
        raise ValueError("The patrol must be idle at a node.")
    if not isinstance(patrol.location, str):
        raise ValueError("The patrol must be at a road node.")
    if patrol.finish_time is not None:
        raise ValueError("A completed patrol cannot act.")
    if patrol.next_decision_time > state.time:
        raise ValueError("The patrol is not ready to decide yet.")

    if isinstance(action, Wait):
        return action
    if isinstance(action, EnterBase):
        if state.config.automatic_base_entry:
            raise ValueError("EnterBase requires a scenario with explicit entry.")
        for base in state.config.bases:
            if base.base_id == action.base_id:
                break
        else:
            raise ValueError(f"Unknown base: {action.base_id}.")
        if patrol.location != base.node_id:
            raise ValueError("The patrol must be at the base's node before entering.")
        check_base_requirements(patrol, base)
        return action
    if not isinstance(action, Move):
        raise ValueError("Expected a Move, Wait or EnterBase action.")

    origin = patrol.location
    destination = action.destination
    for edge in state.config.edges:
        if (edge.origin == origin and edge.destination == destination) or (
            edge.destination == origin and edge.origin == destination
        ):
            break
    else:
        raise ValueError(f"No edge connects {origin} and {destination}.")

    if state.config.automatic_base_entry:
        base = _automatic_base_at(state, destination)
        if base is not None:
            check_base_requirements(patrol, base)

    return Travel(origin, destination, state.time + edge.travel_time)


def _join_queue(state: GameState, patrol_id: str, base_id: str) -> None:
    """Record a request and order it by request time, then patrol ID."""
    patrol = state.patrols[patrol_id]
    patrol.mode = PatrolMode.QUEUED
    patrol.queue_arrival_time = state.time
    queue = state.bases[base_id].queue
    queue.append(patrol_id)
    queue.sort(key=lambda queued_id: (state.patrols[queued_id].queue_arrival_time, queued_id))
    state.events.append(GameEvent(
        time=state.time, kind=EventKind.QUEUE_ENTERED,
        patrol_id=patrol_id, base_id=base_id,
    ))


def _apply_action(
    state: GameState, patrol_id: str, prepared: Travel | Wait | EnterBase
) -> None:
    """Apply an already validated action without advancing time."""
    patrol = state.patrols[patrol_id]
    if isinstance(prepared, Travel):
        patrol.location = prepared
        patrol.mode = PatrolMode.TRAVELING
        patrol.queue_arrival_time = None
        state.events.append(GameEvent(
            time=state.time, kind=EventKind.MOVE_STARTED, patrol_id=patrol_id,
            origin=prepared.origin, destination=prepared.destination,
        ))
    elif isinstance(prepared, EnterBase):
        _join_queue(state, patrol_id, prepared.base_id)
    else:
        patrol.next_decision_time = state.time + 1
        state.events.append(GameEvent(
            time=state.time, kind=EventKind.WAIT_STARTED, patrol_id=patrol_id,
            origin=patrol.location,
        ))


def ready_patrol_ids(state: GameState) -> tuple[str, ...]:
    """Return the sorted IDs that must provide a decision for this minute."""
    if state.status != GameStatus.RUNNING or state.time >= state.config.deadline:
        return ()
    return tuple(sorted(
        patrol_id for patrol_id, patrol in state.patrols.items()
        if patrol.mode == PatrolMode.IDLE
        and isinstance(patrol.location, str)
        and patrol.finish_time is None
        and patrol.next_decision_time <= state.time
    ))


def step(state: GameState, decisions: Mapping[str, Move | Wait | EnterBase | LeaveQueue]) -> None:
    """Apply this minute's decisions, start services, and advance one minute.

    Input is the decision boundary after arrivals/completions at time t. Output
    is the same boundary at t+1 (possibly closed), before new decisions/services.
    The caller collects decisions from the same pre-step state. On a valid
    state, missing, extra or invalid decisions raise ValueError with no changes.
    """
    if state.status != GameStatus.RUNNING:
        raise ValueError("Cannot step after the game has ended.")
    if state.time >= state.config.deadline:
        raise ValueError("Cannot step at or after the deadline.")

    ready = set(ready_patrol_ids(state))
    leaving = {pid for pid, action in decisions.items() if isinstance(action, LeaveQueue)}
    missing = ready - set(decisions)
    extra = set(decisions) - ready - leaving
    if missing or extra:
        raise ValueError(f"Missing decisions: {sorted(missing)}; extra decisions: {sorted(extra)}.")

    prepared = []
    for patrol_id in sorted(decisions):
        decision = decisions[patrol_id]
        if isinstance(decision, LeaveQueue):
            action = _prepare_action(state, patrol_id, decision.next_action, leaving=decision.base_id)
            prepared.append((patrol_id, decision.base_id, action))
        else:
            prepared.append((patrol_id, None, _prepare_action(state, patrol_id, decision)))

    for patrol_id, base_id, action in prepared:
        if base_id is not None:
            state.bases[base_id].queue.remove(patrol_id)
            patrol = state.patrols[patrol_id]
            patrol.queue_arrival_time = None
            patrol.mode = PatrolMode.IDLE
            state.events.append(GameEvent(state.time, EventKind.QUEUE_LEFT,
                                          patrol_id=patrol_id, base_id=base_id))
        _apply_action(state, patrol_id, action)
    start_services(state)
    advance_time(state)


def advance_time(state: GameState) -> None:
    """Advance one minute, complete services, then process travel arrivals.

    Assumes a coherent supported configuration, including its final base ID.
    Completions and arrivals are processed before checking game termination.
    Closed states cannot advance; queues and occupants at timeout are retained
    as a final snapshot, rather than active services or queues.
    """
    if state.status != GameStatus.RUNNING:
        raise ValueError("Cannot advance time after the game has ended.")
    if state.time >= state.config.deadline:
        raise ValueError("Cannot advance time beyond the deadline.")

    state.time += 1
    for config in state.config.bases:
        base = state.bases[config.base_id]
        if base.occupant is None:
            continue
        patrol = state.patrols[base.occupant]
        if patrol.service_end_time != state.time:
            continue

        patrol.completed_bases.add(config.base_id)
        patrol.inventory.update(config.reward_items)
        patrol.service_end_time = None
        patrol.queue_arrival_time = None
        base.occupant = None
        state.events.append(GameEvent(
            time=state.time, kind=EventKind.SERVICE_COMPLETED,
            patrol_id=patrol.patrol_id, base_id=config.base_id,
        ))
        if config.base_id == state.config.final_base_id:
            patrol.mode = PatrolMode.COMPLETED
            patrol.finish_time = state.time
            state.events.append(GameEvent(
                time=state.time, kind=EventKind.PATROL_COMPLETED,
                patrol_id=patrol.patrol_id, base_id=config.base_id,
            ))
        else:
            patrol.mode = PatrolMode.IDLE
            patrol.next_decision_time = state.time

    for patrol_id in sorted(state.patrols):
        patrol = state.patrols[patrol_id]
        travel = patrol.location
        if not isinstance(travel, Travel) or travel.arrival_time != state.time:
            continue

        patrol.location = travel.destination
        state.events.append(GameEvent(
            time=state.time, kind=EventKind.ARRIVED, patrol_id=patrol_id,
            origin=travel.origin, destination=travel.destination,
        ))
        base = _automatic_base_at(state, travel.destination) if state.config.automatic_base_entry else None
        if base is not None:
            _join_queue(state, patrol_id, base.base_id)
        else:
            patrol.mode = PatrolMode.IDLE
            patrol.next_decision_time = state.time
            patrol.queue_arrival_time = None

    _finish_game_if_needed(state)


def _finish_game_if_needed(state: GameState) -> None:
    """Close a valid running game after this minute's completions and arrivals."""
    if all(patrol.mode == PatrolMode.COMPLETED for patrol in state.patrols.values()):
        state.status = GameStatus.COMPLETED
        state.ended_at = state.time
        state.events.append(GameEvent(time=state.time, kind=EventKind.GAME_COMPLETED))
    elif state.time >= state.config.deadline:
        for patrol_id in sorted(state.patrols):
            patrol = state.patrols[patrol_id]
            if patrol.mode != PatrolMode.COMPLETED:
                patrol.mode_before_timeout = patrol.mode
                patrol.mode = PatrolMode.TIMED_OUT
                state.events.append(GameEvent(
                    time=state.time, kind=EventKind.PATROL_TIMED_OUT,
                    patrol_id=patrol_id,
                ))
        state.status = GameStatus.TIMED_OUT
        state.ended_at = state.time
        state.events.append(GameEvent(time=state.time, kind=EventKind.GAME_TIMED_OUT))


def start_services(state: GameState) -> None:
    """Start service at free capacity-one bases, without advancing time.

    Validate all candidates before applying starts. No service starts at or
    after the deadline or game termination. Services are completed by advance_time.
    """
    if state.status != GameStatus.RUNNING or state.time >= state.config.deadline:
        return
    if any(base.capacity != 1 for base in state.config.bases):
        raise NotImplementedError("Service currently supports only capacity-one bases.")

    starts = []
    for config in state.config.bases:
        base = state.bases[config.base_id]
        if base.occupant is not None or not base.queue:
            continue

        patrol = state.patrols[base.queue[0]]
        if patrol.mode != PatrolMode.QUEUED or patrol.location != config.node_id:
            raise ValueError("The first patrol must be queued at this base.")
        check_base_requirements(patrol, config)
        starts.append((config, base, patrol))

    for config, base, patrol in starts:
        base.queue.pop(0)
        base.occupant = patrol.patrol_id
        patrol.mode = PatrolMode.SERVING
        patrol.service_end_time = state.time + config.duration
        patrol.inventory.difference_update(config.consumed_items)
        state.events.append(GameEvent(
            time=state.time, kind=EventKind.SERVICE_STARTED,
            patrol_id=patrol.patrol_id, base_id=config.base_id,
        ))
