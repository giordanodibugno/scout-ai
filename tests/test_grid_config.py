"""Test generati con AI a supporto della verifica dei dati di grid_v1.

Controllano la corrispondenza con SPEC_GRID.md, coordinate, rete, prove e
stato iniziale. Verificano che la geometria non sostituisca il tempo degli
archi. Non verificano ancora la traccia completa della griglia o A*.
"""

from dataclasses import FrozenInstanceError, replace
import unittest

from scout_ai.domain import GameStatus, Move, PatrolMode, Travel, create_initial_state
from scout_ai.scenarios import deterministic_v1, explicit_entry_v1, grid_v1
from scout_ai.simulator import advance_time, start_move


class GridConfigTests(unittest.TestCase):
    def test_grid_preserves_rules_and_places_bases_at_specified_nodes(self) -> None:
        config = grid_v1()
        self.assertEqual(config.scenario_id, "grid_v1")
        self.assertEqual(config.start_node, "N0")
        self.assertEqual(config.deadline, 20)
        self.assertEqual(config.patrol_ids, ("P1", "P2", "P3", "P4"))
        self.assertFalse(config.automatic_base_entry)
        self.assertEqual(config.final_base_id, "F")
        self.assertEqual({base.base_id: base.node_id for base in config.bases},
                         {"A": "N6", "B": "N2", "F": "N8"})
        self.assertEqual(len(config.bases), 3)
        original_bases = {base.base_id: base for base in explicit_entry_v1().bases}
        for base in config.bases:
            original = original_bases[base.base_id]
            self.assertEqual(replace(base, node_id=original.node_id), original)

    def test_grid_has_complete_immutable_coordinates_and_stars_need_none(self) -> None:
        config = grid_v1()
        expected = {
            "N0": (0, 0), "N1": (1, 0), "N2": (2, 0),
            "N3": (0, 1), "N4": (1, 1), "N5": (2, 1),
            "N6": (0, 2), "N7": (1, 2), "N8": (2, 2),
        }
        self.assertEqual({p.node_id: (p.x, p.y) for p in config.node_positions}, expected)
        self.assertEqual(len(config.node_positions), 9)
        self.assertEqual(len(config.nodes), 9)
        self.assertEqual(set(config.nodes), set(expected))
        self.assertIsInstance(config.node_positions, tuple)
        with self.assertRaises(FrozenInstanceError):
            config.node_positions[0].x = 99
        self.assertEqual(deterministic_v1().node_positions, ())
        self.assertEqual(explicit_entry_v1().node_positions, ())

    def test_grid_edges_match_specification_and_connect_all_nodes(self) -> None:
        config = grid_v1()
        expected = {
            ("N0", "N1"): 1, ("N1", "N2"): 1,
            ("N3", "N4"): 1, ("N4", "N5"): 4,
            ("N6", "N7"): 2, ("N7", "N8"): 2,
            ("N0", "N3"): 1, ("N3", "N6"): 1,
            ("N1", "N4"): 1, ("N4", "N7"): 1,
            ("N2", "N5"): 1, ("N5", "N8"): 1,
        }
        self.assertEqual(len(config.edges), 12)
        self.assertEqual(
            {frozenset((edge.origin, edge.destination)): edge.travel_time
             for edge in config.edges},
            {frozenset(pair): cost for pair, cost in expected.items()},
        )
        positions = {p.node_id: p for p in config.node_positions}
        neighbors = {node: set() for node in config.nodes}
        for edge in config.edges:
            origin, destination = positions[edge.origin], positions[edge.destination]
            self.assertEqual(abs(origin.x - destination.x) + abs(origin.y - destination.y), 1)
            self.assertGreaterEqual(edge.travel_time, 1)
            neighbors[edge.origin].add(edge.destination)
            neighbors[edge.destination].add(edge.origin)
        reached = set()
        pending = [config.start_node]
        while pending:
            node = pending.pop()
            if node not in reached:
                reached.add(node)
                pending.extend(neighbors[node] - reached)
        self.assertEqual(reached, set(config.nodes))

    def test_grid_initial_state_has_idle_patrols_in_n0_and_free_bases(self) -> None:
        state = create_initial_state(grid_v1())
        self.assertEqual(state.time, 0)
        self.assertEqual(state.status, GameStatus.RUNNING)
        self.assertIsNone(state.ended_at)
        self.assertEqual(state.events, [])
        self.assertEqual(set(state.patrols), {"P1", "P2", "P3", "P4"})
        for patrol in state.patrols.values():
            self.assertEqual(patrol.location, "N0")
            self.assertEqual(patrol.mode, PatrolMode.IDLE)
            self.assertFalse(patrol.inventory)
            self.assertFalse(patrol.completed_bases)
        self.assertEqual(set(state.bases), {"A", "B", "F"})
        self.assertTrue(all(not base.queue and base.occupant is None
                            for base in state.bases.values()))

    def test_movement_uses_edge_time_not_coordinate_distance(self) -> None:
        state = create_initial_state(replace(grid_v1(), start_node="N4"))
        start_move(state, "P1", Move("N5"))
        self.assertEqual(state.patrols["P1"].location, Travel("N4", "N5", 4))
        advance_time(state)
        self.assertEqual(state.time, 1)
        self.assertEqual(state.patrols["P1"].mode, PatrolMode.TRAVELING)
        self.assertEqual(state.patrols["P1"].location, Travel("N4", "N5", 4))


if __name__ == "__main__":
    unittest.main()
