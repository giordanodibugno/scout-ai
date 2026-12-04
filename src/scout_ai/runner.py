"""Run an explicit-entry game with a destination selector."""

from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, field

from scout_ai.domain import (
    BaseConfig, EnterBase, GameConfig, GameState, GameStatus, LeaveQueue, Move, Wait,
    create_initial_state,
)
from scout_ai.pathfinding import astar_path
from scout_ai.simulator import ready_patrol_ids, step


@dataclass
class RunState:
    """A decision boundary with game facts and committed destinations."""

    game: GameState
    targets: dict[str, BaseConfig] = field(default_factory=dict)


def create_run(config: GameConfig) -> RunState:
    """Start an explicit-entry execution at minute zero."""
    if config.automatic_base_entry:
        raise ValueError("The destination runner requires explicit base entry.")
    return RunState(create_initial_state(config))


def clone_run(run: RunState) -> RunState:
    """Copy game data, history and targets; selectors are supplied separately."""
    return deepcopy(run)


def run_game(
    config: GameConfig, choose_base: Callable[[GameState, str], BaseConfig | None],
    *, reconsider: Callable[[GameState, str, BaseConfig], BaseConfig | None] | None = None,
    on_turn: Callable[[GameState], None] | None = None,
) -> GameState:
    """Select destinations. At a base or in its queue, reconsider may redirect.

    Both callbacks read the same pre-turn state. Returning None from reconsider
    keeps the target or queue position. A redirect supplies a different eligible base.
    """
    return continue_run(create_run(config), choose_base, reconsider=reconsider, on_turn=on_turn)


def continue_run(
    run: RunState, choose_base: Callable[[GameState, str], BaseConfig | None],
    *, reconsider: Callable[[GameState, str, BaseConfig], BaseConfig | None] | None = None,
    on_turn: Callable[[GameState], None] | None = None,
) -> GameState:
    """Advance this run to closure, retaining its existing history and targets.

    Selectors must read game state without modifying it. Supply independent
    selectors/RNGs for independent branches. Use clone_run to preserve the source.
    """
    while run.game.status == GameStatus.RUNNING:
        advance_run(run, choose_base, reconsider=reconsider)
        if on_turn is not None:
            on_turn(run.game)
    return run.game


def advance_run(
    run: RunState, choose_base: Callable[[GameState, str], BaseConfig | None],
    *, reconsider: Callable[[GameState, str, BaseConfig], BaseConfig | None] | None = None,
) -> None:
    """Execute one runner turn, committing targets only after step succeeds."""
    state = run.game
    if state.config.automatic_base_entry:
        raise ValueError("The destination runner requires explicit base entry.")
    if state.status != GameStatus.RUNNING:
        raise ValueError("Cannot advance a closed run.")
    targets = run.targets.copy()
    decisions: dict[str, Move | EnterBase | Wait | LeaveQueue] = {}
    if reconsider is not None:
        for base in state.config.bases:
            for patrol_id in state.bases[base.base_id].queue:
                alternative = reconsider(state, patrol_id, base)
                if alternative is not None and alternative.base_id != base.base_id:
                    action = _action_towards(state, patrol_id, alternative)
                    decisions[patrol_id] = LeaveQueue(base.base_id, action)
                    if isinstance(action, Move):
                        targets[patrol_id] = alternative
    for patrol_id in ready_patrol_ids(state):
        target = targets.get(patrol_id)
        if target is None:
            target = choose_base(state, patrol_id)
            if target is None:
                decisions[patrol_id] = Wait()
                continue
            targets[patrol_id] = target

        if reconsider is not None and state.patrols[patrol_id].location == target.node_id:
            alternative = reconsider(state, patrol_id, target)
            if alternative is not None:
                target = alternative
                targets[patrol_id] = target
        action = _action_towards(state, patrol_id, target)
        decisions[patrol_id] = action
        if isinstance(action, EnterBase):
            del targets[patrol_id]
    step(state, decisions)
    run.targets = targets


def _action_towards(state: GameState, patrol_id: str, base: BaseConfig) -> EnterBase | Move:
    location = state.patrols[patrol_id].location
    if location == base.node_id:
        return EnterBase(base.base_id)
    path = astar_path(state.config, location, base.node_id)
    if path is None:
        raise ValueError(f"No road path for {patrol_id} to base {base.base_id}.")
    return Move(path.nodes[1])
