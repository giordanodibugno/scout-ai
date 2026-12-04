"""Decision nodes and deterministic transitions for MCTS.

Other patrols keep commitments and use greedy for new choices. No queue
reconsideration. Tree snapshots must not be modified by callers.
"""

from dataclasses import dataclass, field
from functools import cached_property

from scout_ai.decisions import candidate_bases, choose_greedy_base
from scout_ai.domain import BaseConfig, GameState, GameStatus
from scout_ai.runner import RunState, advance_run, clone_run
from scout_ai.simulator import ready_patrol_ids


def _is_terminal(run: RunState, patrol_id: str) -> bool:
    return (run.game.status != GameStatus.RUNNING
            or run.game.patrols[patrol_id].finish_time is not None)


def _validate_boundary(run: RunState, patrol_id: str) -> None:
    if run.game.config.automatic_base_entry or patrol_id not in run.game.patrols:
        raise ValueError("Search requires explicit entry and a known patrol.")
    if not _is_terminal(run, patrol_id):
        if patrol_id in run.targets or patrol_id not in ready_patrol_ids(run.game):
            raise ValueError("Search requires a free patrol without a committed destination.")


def advance_to_next_decision(
    source: RunState, patrol_id: str, base_id: str | None,
) -> RunState:
    """Copy and simulate one destination until the next free decision or termination.

    None means a forced one-minute wait, allowed only without candidate bases.
    Intermediate road arrivals retain their target and are not new decisions.
    """
    _validate_boundary(source, patrol_id)
    if _is_terminal(source, patrol_id):
        raise ValueError("Cannot advance a terminal search state.")
    candidates = {base.base_id: base for base in candidate_bases(source.game, patrol_id)}
    if base_id is None:
        if candidates:
            raise ValueError("Forced waiting requires no candidate bases.")
    elif base_id not in candidates:
        raise ValueError("The destination must be a candidate base.")

    branch = clone_run(source)
    if base_id is not None:
        branch.targets[patrol_id] = candidates[base_id]

    def select(state: GameState, choosing_id: str) -> BaseConfig | None:
        # The evaluated patrol already has a target, or must wait once.
        if choosing_id == patrol_id:
            return None
        return choose_greedy_base(state, choosing_id)

    while True:
        advance_run(branch, select)
        if _is_terminal(branch, patrol_id):
            return branch
        if patrol_id not in branch.targets and patrol_id in ready_patrol_ids(branch.game):
            return branch


@dataclass(eq=False)
class SearchNode:
    """Owned snapshot plus tree links and statistics, initially unevaluated.

    Build via create_root/expand_node. None labels a forced-wait edge (or root).
    Expanding a child is not a reward sample: visits and total_reward stay zero.
    """

    run: RunState = field(repr=False)
    patrol_id: str
    parent: "SearchNode | None" = field(default=None, repr=False)
    incoming_base_id: str | None = None
    children: dict[str | None, "SearchNode"] = field(default_factory=dict, repr=False)
    visits: int = 0
    total_reward: float = 0.0

    @property
    def is_terminal(self) -> bool:
        return _is_terminal(self.run, self.patrol_id)

    @cached_property
    def available_actions(self) -> tuple[str | None, ...]:
        if self.is_terminal:
            return ()
        bases = candidate_bases(self.run.game, self.patrol_id)
        return tuple(base.base_id for base in bases) if bases else (None,)

    @property
    def untried_actions(self) -> tuple[str | None, ...]:
        return tuple(action for action in self.available_actions if action not in self.children)


def create_root(source: RunState, patrol_id: str) -> SearchNode:
    """Create an independent root at a decision boundary or terminal state."""
    _validate_boundary(source, patrol_id)
    return SearchNode(run=clone_run(source), patrol_id=patrol_id)


def expand_node(node: SearchNode, base_id: str | None) -> SearchNode:
    """Add one unexpanded action, preserving the parent snapshot and statistics."""
    if base_id not in node.untried_actions:
        raise ValueError("Expansion requires an available, unexpanded action.")
    branch = advance_to_next_decision(node.run, node.patrol_id, base_id)
    child = SearchNode(run=branch, patrol_id=node.patrol_id, parent=node,
                       incoming_base_id=base_id)
    node.children[base_id] = child
    return child
