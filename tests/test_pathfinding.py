"""Test generati con AI a supporto della verifica di A* sui percorsi stradali.

Usano esempi manuali e un riferimento Dijkstra senza euristica e senza heap.
Controllano anche impossibilita, spareggi, input errati e scelta sicura della
stima. Non verificano una strategia di scelta delle basi.
"""

from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from math import inf
import unittest

from scout_ai.domain import Edge, GameConfig
from scout_ai.pathfinding import astar_path
from scout_ai.scenarios import deterministic_v1, explicit_entry_v1, grid_v1


def dijkstra_cost(config: GameConfig, start: str, goal: str) -> int | None:
    """Independent small-graph oracle, choosing the least distance by scanning."""
    distances = {node: inf for node in config.nodes}
    distances[start] = 0
    pending = set(config.nodes)
    while pending:
        current = min(pending, key=lambda node: (distances[node], node))
        if distances[current] == inf:
            return None
        if current == goal:
            return distances[current]
        pending.remove(current)
        for edge in config.edges:
            if edge.origin == current:
                destination = edge.destination
            elif edge.destination == current:
                destination = edge.origin
            else:
                continue
            if destination in pending:
                distances[destination] = min(
                    distances[destination], distances[current] + edge.travel_time,
                )
    return None


class PathfindingTests(unittest.TestCase):
    def test_weighted_detour_beats_direct_edge(self) -> None:
        result = astar_path(grid_v1(), "N4", "N5")
        self.assertIsNotNone(result)
        self.assertEqual(result.nodes, ("N4", "N1", "N2", "N5"))
        self.assertEqual(result.cost, 3)
        self.assertEqual(result.heuristic_name, "manhattan")

    def test_all_81_grid_pairs_match_independent_dijkstra_and_valid_edges(self) -> None:
        config = grid_v1()
        costs = {}
        for edge in config.edges:
            costs[edge.origin, edge.destination] = edge.travel_time
            costs[edge.destination, edge.origin] = edge.travel_time
        for start in config.nodes:
            for goal in config.nodes:
                with self.subTest(start=start, goal=goal):
                    result = astar_path(config, start, goal)
                    self.assertIsNotNone(result)
                    self.assertEqual(result.cost, dijkstra_cost(config, start, goal))
                    self.assertEqual(result.nodes[0], start)
                    self.assertEqual(result.nodes[-1], goal)
                    self.assertEqual(len(result.nodes), len(set(result.nodes)))
                    self.assertEqual(sum(costs[u, v] for u, v in
                                         zip(result.nodes, result.nodes[1:])), result.cost)
                    self.assertLessEqual(result.expanded_nodes, len(config.nodes) - 1)
                    self.assertEqual(result.heuristic_name, "manhattan")

    def test_start_equal_to_goal_needs_no_move_or_expansion(self) -> None:
        result = astar_path(grid_v1(), "N5", "N5")
        self.assertEqual(result.nodes, ("N5",))
        self.assertEqual(result.cost, 0)
        self.assertEqual(result.expanded_nodes, 0)

    def test_unreachable_goal_returns_none(self) -> None:
        config = grid_v1()
        isolated = replace(config, edges=tuple(edge for edge in config.edges
                                               if "N8" not in (edge.origin, edge.destination)))
        self.assertIsNone(astar_path(isolated, "N0", "N8"))
        self.assertIsNone(astar_path(isolated, "N8", "N0"))
        self.assertIsNone(dijkstra_cost(isolated, "N0", "N8"))

    def test_ties_do_not_depend_on_storage_order(self) -> None:
        config = grid_v1()
        reordered = replace(config, nodes=tuple(reversed(config.nodes)),
                            edges=tuple(reversed(config.edges)),
                            node_positions=tuple(reversed(config.node_positions)))
        self.assertEqual(astar_path(config, "N6", "N2"),
                         astar_path(reordered, "N6", "N2"))

    def test_maps_without_coordinates_use_zero_heuristic(self) -> None:
        for config, start, goal in (
            (deterministic_v1(), "A", "B"),
            (explicit_entry_v1(), "N1", "N2"),
            (replace(grid_v1(), node_positions=()), "N4", "N5"),
        ):
            with self.subTest(scenario=config.scenario_id):
                result = astar_path(config, start, goal)
                self.assertEqual(result.heuristic_name, "zero")
                self.assertEqual(result.cost, dijkstra_cost(config, start, goal))

    def test_shortcut_that_breaks_manhattan_uses_zero_and_still_finds_optimum(self) -> None:
        config = grid_v1()
        shortcut = replace(config, edges=(*config.edges, Edge("N0", "N8", 1)))
        result = astar_path(shortcut, "N3", "N8")
        self.assertEqual(result.heuristic_name, "zero")
        self.assertEqual(result.nodes, ("N3", "N0", "N8"))
        self.assertEqual(result.cost, 2)
        self.assertEqual(result.cost, dijkstra_cost(shortcut, "N3", "N8"))

    def test_improved_arrival_replaces_predecessor_and_skips_stale_entry(self) -> None:
        config = replace(grid_v1(), nodes=("S", "A", "B", "G"), node_positions=(),
                         start_node="S", bases=(), edges=(
                             Edge("S", "A", 5), Edge("S", "B", 1), Edge("B", "A", 1),
                             Edge("A", "G", 10), Edge("B", "G", 50),
                         ))
        result = astar_path(config, "S", "G")
        self.assertEqual(result.nodes, ("S", "B", "A", "G"))
        self.assertEqual(result.cost, 12)
        self.assertEqual(result.expanded_nodes, 3)

    def test_invalid_graph_or_queries_are_rejected_and_inputs_are_preserved(self) -> None:
        config = grid_v1()
        invalid_configs = [
            replace(config, nodes=(*config.nodes, "N0")),
            replace(config, edges=(*config.edges, Edge("N0", "unknown", 1))),
            replace(config, edges=(*config.edges, Edge("N1", "N0", 1))),
            replace(config, node_positions=config.node_positions[:-1]),
            replace(config, node_positions=(*config.node_positions, config.node_positions[0])),
        ]
        for cost in (0, -1, 0.5):
            invalid_configs.append(replace(config, edges=(replace(config.edges[0], travel_time=cost),)))
        for invalid in invalid_configs:
            with self.subTest(config=invalid):
                with self.assertRaises(ValueError):
                    astar_path(invalid, "N0", "N8")
        for start, goal in (("unknown", "N8"), ("N0", "unknown")):
            with self.assertRaises(ValueError):
                astar_path(config, start, goal)
        before = deepcopy(config)
        result = astar_path(config, "N0", "N8")
        self.assertEqual(result, astar_path(config, "N0", "N8"))
        with self.assertRaises(FrozenInstanceError):
            result.cost = 99
        self.assertEqual(config, before)


if __name__ == "__main__":
    unittest.main()
