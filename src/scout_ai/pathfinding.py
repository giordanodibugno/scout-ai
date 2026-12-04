"""Shortest road paths, independent of patrol state, services and queues."""

from dataclasses import dataclass
from heapq import heappop, heappush

from scout_ai.domain import GameConfig
from scout_ai.heuristics import manhattan_minutes


@dataclass(frozen=True)
class PathResult:
    """Road nodes including endpoints, travel minutes and search diagnostics."""

    nodes: tuple[str, ...]
    cost: int
    expanded_nodes: int
    heuristic_name: str


def astar_path(config: GameConfig, start: str, goal: str) -> PathResult | None:
    """Find a minimum-time undirected road path, or None if unreachable.

    Costs must be positive integers and each undirected edge stored once.
    With complete coordinates, Manhattan is used only if every edge costs
    at least its Manhattan distance converted to travel minutes. Otherwise h=0
    preserves correctness. Provided but incomplete coordinates are rejected.

    Ties use (f, node ID); neighbors are sorted by ID and equal-cost arrivals
    keep the first predecessor. Expanded nodes count processed neighbor lists,
    excluding the goal. No time or expansion cutoff is applied.
    """
    if len(set(config.nodes)) != len(config.nodes):
        raise ValueError("Road node IDs must be unique.")
    neighbors: dict[str, dict[str, int]] = {node: {} for node in config.nodes}
    if start not in neighbors or goal not in neighbors:
        raise ValueError("Start and goal must be known road nodes.")
    for edge in config.edges:
        if edge.origin not in neighbors or edge.destination not in neighbors:
            raise ValueError("Road edges must connect known nodes.")
        if type(edge.travel_time) is not int or edge.travel_time <= 0:
            raise ValueError("Road travel times must be positive integers.")
        if edge.destination in neighbors[edge.origin]:
            raise ValueError("Each undirected road edge must be stored once.")
        neighbors[edge.origin][edge.destination] = edge.travel_time
        neighbors[edge.destination][edge.origin] = edge.travel_time

    positions = {position.node_id: position for position in config.node_positions}
    if config.node_positions and (
        len(positions) != len(config.node_positions) or set(positions) != set(config.nodes)
    ):
        raise ValueError("Provided coordinates must identify every road node exactly once.")
    speed = config.coordinate_units_per_minute
    if type(speed) is not int or speed < 1:
        raise ValueError("Coordinate units per minute must be a positive integer.")

    def travel_bound(origin: str, destination: str) -> int:
        return manhattan_minutes(positions[origin], positions[destination], speed)

    use_manhattan = bool(positions) and all(
        edge.travel_time >= travel_bound(edge.origin, edge.destination)
        for edge in config.edges
    )
    heuristic_name = "manhattan" if use_manhattan else "zero"

    def estimate(node: str) -> int:
        return travel_bound(node, goal) if use_manhattan else 0

    best_cost = {start: 0}
    came_from: dict[str, str] = {}
    frontier = [(estimate(start), start, 0)]
    expanded_nodes = 0
    while frontier:
        _, current, current_cost = heappop(frontier)
        # A better arrival may have superseded this heap entry.
        if current_cost != best_cost[current]:
            continue
        if current == goal:
            path = [goal]
            while path[-1] != start:
                path.append(came_from[path[-1]])
            return PathResult(tuple(reversed(path)), current_cost, expanded_nodes, heuristic_name)

        expanded_nodes += 1
        for destination, travel_time in sorted(neighbors[current].items()):
            candidate_cost = current_cost + travel_time
            previous_cost = best_cost.get(destination)
            if previous_cost is not None and candidate_cost >= previous_cost:
                continue
            best_cost[destination] = candidate_cost
            came_from[destination] = current
            heappush(frontier, (candidate_cost + estimate(destination), destination, candidate_cost))
    return None
