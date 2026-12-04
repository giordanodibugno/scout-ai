"""Geometric estimates for future road-path search, independent of game state."""

from scout_ai.domain import NodePosition


def manhattan_heuristic(origin: NodePosition, goal: NodePosition) -> int:
    """Return the Manhattan distance in the coordinates' own units.

    In grid_v1 each unit gives a lower bound of one minute. Metric maps
    convert this distance to minutes before using it as an A* estimate.
    """
    return abs(origin.x - goal.x) + abs(origin.y - goal.y)


def manhattan_minutes(origin: NodePosition, goal: NodePosition, units_per_minute: int) -> int:
    """Round rectilinear distance up to whole simulation minutes at a positive speed."""
    distance = manhattan_heuristic(origin, goal)
    return (distance + units_per_minute - 1) // units_per_minute
