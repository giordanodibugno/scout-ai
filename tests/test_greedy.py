"""Test generati con AI per greedy con durata e scelta della base piu vicina.

Usano costi calcolabili a mano per distinguere viaggio, durata ed euristica.
Verificano spareggi, alternative ammissibili e assenza di effetti; non sono
un confronto sperimentale delle prestazioni della politica nel gioco.
"""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.decisions import choose_greedy_base, choose_nearest_base
from scout_ai.domain import Move, create_initial_state
from scout_ai.scenarios import deterministic_v1, grid_v1
from scout_ai.simulator import start_move


class GreedyBaseTests(unittest.TestCase):
    def test_initial_choice_is_a_with_score_four_and_has_no_effects(self) -> None:
        state = create_initial_state(grid_v1())
        before = deepcopy(state)
        for _ in range(2):
            selected = choose_greedy_base(state, "P1")
            self.assertEqual(selected.base_id, "A")  # A: 2+2=4; B: 2+3=5.
            self.assertEqual(selected, state.config.bases[0])
        self.assertEqual(state, before)

    def test_farther_base_can_win_because_its_service_is_shorter(self) -> None:
        config = grid_v1()
        bases = tuple(replace(base, node_id="N3", duration=10) if base.base_id == "A"
                      else base for base in config.bases)
        state = create_initial_state(replace(config, bases=bases))
        self.assertEqual(choose_greedy_base(state, "P1").base_id, "B")
        self.assertEqual(choose_nearest_base(state, "P1").base_id, "A")
        # A: 1+10=11; B: 2+3=5. Nearest alone would choose A.

    def test_shortest_path_cost_is_used_instead_of_manhattan_estimate(self) -> None:
        config = grid_v1()
        bases = tuple(replace(base, node_id="N5", duration=2) if base.base_id == "A"
                      else replace(base, node_id="N6", duration=2) if base.base_id == "B"
                      else base for base in config.bases)
        state = create_initial_state(replace(config, start_node="N4", bases=bases))
        self.assertEqual(choose_greedy_base(state, "P1").base_id, "B")
        self.assertEqual(choose_nearest_base(state, "P1").base_id, "B")
        # A: actual 3+2=5, Manhattan 1+2=3. B: actual 2+2=4.

    def test_equal_scores_use_base_id_independently_of_storage_order(self) -> None:
        config = grid_v1()
        bases = tuple(replace(base, duration=2) for base in config.bases)
        for order in (bases, tuple(reversed(bases))):
            state = create_initial_state(replace(config, bases=order))
            self.assertEqual(choose_greedy_base(state, "P1").base_id, "A")

    def test_completed_bases_and_missing_items_are_excluded_even_at_goal_node(self) -> None:
        state = create_initial_state(grid_v1())
        patrol = state.patrols["P1"]
        patrol.completed_bases.add("A")
        patrol.inventory.add("token")
        self.assertEqual(choose_greedy_base(state, "P1").base_id, "B")
        patrol.completed_bases.add("B")
        patrol.location = "N8"
        self.assertIsNone(choose_greedy_base(state, "P1"))  # Missing map.
        patrol.inventory.add("map")
        self.assertEqual(choose_greedy_base(state, "P1").base_id, "F")

    def test_unreachable_cheaper_base_is_not_chosen(self) -> None:
        config = grid_v1()
        isolated = replace(config, edges=tuple(edge for edge in config.edges
                                               if "N6" not in (edge.origin, edge.destination)))
        state = create_initial_state(isolated)
        self.assertEqual(choose_greedy_base(state, "P1").base_id, "B")

    def test_unavailable_patrol_has_no_choice_and_invalid_queries_are_rejected(self) -> None:
        state = create_initial_state(grid_v1())
        start_move(state, "P1", Move("N3"))
        before = deepcopy(state)
        self.assertIsNone(choose_greedy_base(state, "P1"))
        self.assertEqual(state, before)
        with self.assertRaises(ValueError):
            choose_greedy_base(state, "unknown")
        with self.assertRaises(ValueError):
            choose_greedy_base(create_initial_state(deterministic_v1()), "P1")


class NearestBaseTests(unittest.TestCase):
    def test_durations_do_not_change_choice_and_ties_are_stable_without_effects(self) -> None:
        config = grid_v1()
        changed = tuple(replace(base, duration=100 if base.base_id == "A" else 1)
                        for base in config.bases)
        for bases in (config.bases, changed, tuple(reversed(changed))):
            state = create_initial_state(replace(config, bases=bases))
            before = deepcopy(state)
            self.assertEqual(choose_nearest_base(state, "P1").base_id, "A")
            self.assertEqual(choose_nearest_base(state, "P1").base_id, "A")
            self.assertEqual(state, before)

    def test_current_node_and_requirements_filter_the_nearest_choice(self) -> None:
        state = create_initial_state(grid_v1())
        patrol = state.patrols["P1"]
        patrol.location = "N2"
        self.assertEqual(choose_nearest_base(state, "P1").base_id, "B")
        patrol.completed_bases.add("B")
        patrol.inventory.add("map")
        self.assertEqual(choose_nearest_base(state, "P1").base_id, "A")
        patrol.completed_bases.add("A")
        self.assertIsNone(choose_nearest_base(state, "P1"))  # Missing token for F.
        patrol.inventory.add("token")
        self.assertEqual(choose_nearest_base(state, "P1").base_id, "F")

    def test_unavailable_patrol_has_no_choice_and_invalid_queries_are_rejected(self) -> None:
        state = create_initial_state(grid_v1())
        start_move(state, "P1", Move("N3"))
        self.assertIsNone(choose_nearest_base(state, "P1"))
        with self.assertRaises(ValueError):
            choose_nearest_base(state, "unknown")
        with self.assertRaises(ValueError):
            choose_nearest_base(create_initial_state(deterministic_v1()), "P1")


if __name__ == "__main__":
    unittest.main()
