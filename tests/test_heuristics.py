"""Test generati con AI a supporto della verifica dell'euristica Manhattan.

Confrontano esempi manuali e tutte le coppie di grid_v1 con un riferimento
Floyd-Warshall indipendente dall'euristica; controllano la consistenza su
ogni arco nei due versi e per ogni obiettivo. Non verificano ancora A*.
"""

from math import inf
import unittest

from scout_ai.heuristics import manhattan_heuristic
from scout_ai.scenarios import grid_v1


class HeuristicTests(unittest.TestCase):
    def test_estimates_match_manual_examples(self) -> None:
        positions = {position.node_id: position for position in grid_v1().node_positions}
        examples = (
            ("N0", "N8", 4), ("N4", "N5", 1),
            ("N6", "N2", 4), ("N6", "N8", 2), ("N5", "N5", 0),
        )
        for origin, goal, expected in examples:
            with self.subTest(origin=origin, goal=goal):
                self.assertEqual(manhattan_heuristic(positions[origin], positions[goal]), expected)

    def test_is_admissible_for_all_81_grid_node_pairs(self) -> None:
        config = grid_v1()
        positions = {position.node_id: position for position in config.node_positions}
        # Exact road costs use only edge weights, without coordinate estimates.
        distances = {(u, v): 0 if u == v else inf for u in config.nodes for v in config.nodes}
        for edge in config.edges:
            distances[edge.origin, edge.destination] = edge.travel_time
            distances[edge.destination, edge.origin] = edge.travel_time
        for middle in config.nodes:
            for origin in config.nodes:
                for goal in config.nodes:
                    distances[origin, goal] = min(
                        distances[origin, goal],
                        distances[origin, middle] + distances[middle, goal],
                    )
        self.assertEqual(distances["N4", "N5"], 3)
        for origin in config.nodes:
            for goal in config.nodes:
                with self.subTest(origin=origin, goal=goal):
                    estimate = manhattan_heuristic(positions[origin], positions[goal])
                    self.assertLess(distances[origin, goal], inf)
                    self.assertGreaterEqual(estimate, 0)
                    self.assertLessEqual(estimate, distances[origin, goal])
                    if origin == goal:
                        self.assertEqual(estimate, 0)

    def test_is_consistent_for_all_216_edge_direction_and_goal_combinations(self) -> None:
        config = grid_v1()
        positions = {position.node_id: position for position in config.node_positions}
        for edge in config.edges:
            for origin, destination in ((edge.origin, edge.destination),
                                        (edge.destination, edge.origin)):
                for goal in config.nodes:
                    with self.subTest(origin=origin, destination=destination, goal=goal):
                        self.assertLessEqual(
                            manhattan_heuristic(positions[origin], positions[goal]),
                            edge.travel_time + manhattan_heuristic(
                                positions[destination], positions[goal],
                            ),
                        )


if __name__ == "__main__":
    unittest.main()
