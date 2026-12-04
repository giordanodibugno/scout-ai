"""Single-patrol Monte Carlo tree search at destination decision boundaries."""

from collections.abc import Callable
from dataclasses import dataclass
from math import log, sqrt
from random import Random
from time import perf_counter

from scout_ai.domain import BaseConfig, GameConfig, GameState
from scout_ai.rollouts import completion_reward, finish_rollout
from scout_ai.runner import RunState, clone_run, continue_run, create_run
from scout_ai.search_tree import SearchNode, create_root, expand_node


DEFAULT_ITERATIONS = 100
EXPLORATION = sqrt(2)


@dataclass(frozen=True)
class SearchResult:
    root: SearchNode
    destination: BaseConfig | None
    simulated_steps: int
    elapsed_seconds: float


def _select_uct(parent: SearchNode) -> SearchNode:
    """Called only after every child has received its first sample."""
    log_visits = log(parent.visits)

    def rank(child: SearchNode) -> tuple[float, str]:
        mean = child.total_reward / child.visits
        bonus = EXPLORATION * sqrt(log_visits / child.visits)
        return -(mean + bonus), child.incoming_base_id or ""

    return min(parent.children.values(), key=rank)


def search_destination(
    source: RunState, patrol_id: str, *, iterations: int = DEFAULT_ITERATIONS, seed: int = 0,
) -> SearchResult:
    """Run a fresh search from the pre-turn state. None denotes wait or a terminal root."""
    if type(iterations) is not int or iterations < 1:
        raise ValueError("MCTS requires a positive integer iteration budget.")
    start = perf_counter()
    root = create_root(source, patrol_id)
    if root.is_terminal:
        return SearchResult(root, None, 0, perf_counter() - start)

    rng = Random(seed)
    simulated_steps = 0
    for _ in range(iterations):
        node = root
        while not node.is_terminal:
            untried = node.untried_actions
            if untried:
                child = expand_node(node, rng.choice(untried))
                simulated_steps += child.run.game.time - node.run.game.time
                node = child
                break
            node = _select_uct(node)

        outcome = node.run
        if not node.is_terminal:
            outcome = clone_run(node.run)
            finish_rollout(outcome, patrol_id, seed=rng.getrandbits(64))
            simulated_steps += outcome.game.time - node.run.game.time

        reward = completion_reward(root.run.game.time, outcome.game.config.deadline,
                                   outcome.game.patrols[patrol_id].finish_time)
        ancestor = node
        while ancestor is not None:
            ancestor.visits += 1
            ancestor.total_reward += reward
            ancestor = ancestor.parent

    # Play the most visited action. Break ties by mean reward, then base ID.
    best = min(root.children.values(), key=lambda child: (
        -child.visits, -child.total_reward / child.visits, child.incoming_base_id or "",
    ))
    destination = next((base for base in source.game.config.bases
                        if base.base_id == best.incoming_base_id), None)
    return SearchResult(root, destination, simulated_steps, perf_counter() - start)


def run_mcts_game(
    config: GameConfig, *, iterations: int = DEFAULT_ITERATIONS, seed: int = 0,
    on_decision: Callable[[SearchResult], None] | None = None,
    on_turn: Callable[[GameState], None] | None = None,
) -> GameState:
    """Each real patrol searches independently using the same pre-turn commitments."""
    run = create_run(config)

    def choose(state: GameState, patrol_id: str) -> BaseConfig | None:
        # The runner commits this turn's new destinations only after step.
        result = search_destination(run, patrol_id, iterations=iterations, seed=seed)
        if on_decision is not None:
            on_decision(result)
        return result.destination

    return continue_run(run, choose, on_turn=on_turn)
