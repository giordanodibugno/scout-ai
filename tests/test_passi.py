"""Test generati con AI per verificare mappa, tempi a piedi e uso nel simulatore."""

from dataclasses import replace
import unittest

from scout_ai.domain import Move, create_initial_state
from scout_ai.optimization import search_local
from scout_ai.pathfinding import astar_path
from scout_ai.scenarios import PASSI_V1_CANDIDATE_SITES, passi_v1
from scout_ai.simulator import step


class PassiMapTests(unittest.TestCase):
    def test_all_nodes_reachable_and_candidate_sites_fixed(self):
        game = passi_v1()
        self.assertEqual(game.start_node, "P")
        self.assertEqual(PASSI_V1_CANDIDATE_SITES, tuple(f"C{i}" for i in range(1, 10)))
        self.assertTrue(set(PASSI_V1_CANDIDATE_SITES) <= set(game.nodes))
        self.assertEqual((len(game.nodes), len(game.edges)), (33, 43))
        for node in game.nodes:
            self.assertIsNotNone(astar_path(game, "P", node), node)

    def test_confirmed_links_in_both_directions(self):
        game = passi_v1()
        for road, minutes in (
            (("C8", "sanctis_c8", "sanctis_c4", "C4"), 3),
            (("C6", "east_c6", "C9"), 2),
        ):
            for expected in (road, road[::-1]):
                result = astar_path(game, expected[0], expected[-1])
                self.assertEqual((result.nodes, result.cost), (expected, minutes))

    def test_patrol_reaches_c9_via_the_east_junction_in_two_minutes(self):
        config = replace(passi_v1(), start_node="C6", patrol_ids=("P1",))
        state = create_initial_state(config)
        for minute, destination in enumerate(("east_c6", "C9"), start=1):
            step(state, {"P1": Move(destination)})
            self.assertEqual((state.time, state.patrols["P1"].location), (minute, destination))

    def test_minute_estimate_matches_uniform_cost_search_between_sites(self):
        game = passi_v1()
        reference = replace(game, node_positions=())
        for start in (game.start_node, *PASSI_V1_CANDIDATE_SITES):
            for goal in PASSI_V1_CANDIDATE_SITES:
                route = astar_path(game, start, goal)
                self.assertEqual(route.heuristic_name, "manhattan")
                self.assertEqual(route.cost, astar_path(reference, start, goal).cost)
        with self.assertRaises(ValueError):
            astar_path(replace(game, coordinate_units_per_minute=0), "P", "C1")

    def test_initial_placement_runs_a_complete_evaluation(self):
        result = search_local(passi_v1(), PASSI_V1_CANDIDATE_SITES, max_evaluations=1)
        self.assertEqual(result.best.base_nodes, (("A", "C5"), ("B", "C8"), ("F", "C6")))
        self.assertEqual(result.best.completed_patrols, 1)
        self.assertEqual(result.best.queue_wait_total, 18)
