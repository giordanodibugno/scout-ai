"""Test generati con AI per la selezione delle basi candidate.

Verificano requisiti condivisi con il motore, raggiungibilita, disponibilita
a decidere e assenza di effetti. Non verificano ancora una politica greedy.
"""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.decisions import candidate_bases
from scout_ai.demo import run_astar_game
from scout_ai.domain import Edge, EnterBase, Move, Wait, create_initial_state
from scout_ai.scenarios import deterministic_v1, explicit_entry_v1, grid_v1
from scout_ai.simulator import (
    advance_time, start_enter_base, start_move, start_services, start_wait, step,
)


class CandidateBasesTests(unittest.TestCase):
    def candidate_ids(self, state, patrol_id="P1") -> tuple[str, ...]:
        return tuple(base.base_id for base in candidate_bases(state, patrol_id))

    def test_initial_candidates_are_sorted_repeatable_and_do_not_change_state(self) -> None:
        config = grid_v1()
        state = create_initial_state(replace(config, bases=tuple(reversed(config.bases))))
        before = deepcopy(state)
        for _ in range(2):
            self.assertEqual(self.candidate_ids(state), ("A", "B"))
        self.assertEqual(state, before)

    def test_progress_and_inventory_determine_candidates(self) -> None:
        state = create_initial_state(grid_v1())
        patrol = state.patrols["P1"]
        patrol.completed_bases.add("A")
        patrol.inventory.add("token")
        self.assertEqual(self.candidate_ids(state), ("B",))
        patrol.completed_bases.add("B")
        for inventory in (set(), {"token"}, {"map"}):
            with self.subTest(inventory=inventory):
                patrol.inventory = inventory.copy()
                self.assertEqual(self.candidate_ids(state), ())
        patrol.inventory = {"token", "map"}
        self.assertEqual(self.candidate_ids(state), ("F",))
        patrol.completed_bases.add("F")
        self.assertEqual(self.candidate_ids(state), ())

    def test_unknown_patrol_and_automatic_entry_are_rejected_without_effects(self) -> None:
        for config, patrol_id in ((grid_v1(), "unknown"), (deterministic_v1(), "P1")):
            state = create_initial_state(config)
            before = deepcopy(state)
            with self.assertRaises(ValueError):
                candidate_bases(state, patrol_id)
            self.assertEqual(state, before)

    def test_traveling_and_voluntary_wait_prevent_a_new_decision(self) -> None:
        state = create_initial_state(grid_v1())
        start_move(state, "P1", Move("N3"))
        self.assertEqual(self.candidate_ids(state), ())
        advance_time(state)
        self.assertEqual(self.candidate_ids(state), ("A", "B"))
        start_wait(state, "P1", Wait())
        self.assertEqual(self.candidate_ids(state), ())
        advance_time(state)
        self.assertEqual(self.candidate_ids(state), ("A", "B"))

    def test_queued_serving_and_closed_patrols_have_no_candidates(self) -> None:
        state = create_initial_state(explicit_entry_v1())
        step(state, {patrol_id: Move("N1") for patrol_id in state.patrols})
        step(state, {patrol_id: EnterBase("A") for patrol_id in state.patrols})
        self.assertEqual(self.candidate_ids(state, "P1"), ())  # Serving.
        self.assertEqual(self.candidate_ids(state, "P2"), ())  # Queued.
        for deadline in (20, 21):
            closed = run_astar_game(replace(grid_v1(), deadline=deadline))
            before = deepcopy(closed)
            for patrol_id in closed.patrols:
                self.assertEqual(self.candidate_ids(closed, patrol_id), ())
            self.assertEqual(closed, before)

    def test_unreachable_base_is_excluded_but_blocked_base_does_not_block_transit(self) -> None:
        config = grid_v1()
        isolated = replace(config, edges=tuple(edge for edge in config.edges
                                               if "N6" not in (edge.origin, edge.destination)))
        self.assertEqual(self.candidate_ids(create_initial_state(isolated)), ("B",))
        via_final = replace(explicit_entry_v1(), edges=(
            Edge("S", "N3", 1), Edge("N3", "N1", 1), Edge("N3", "N2", 1),
        ))
        self.assertEqual(self.candidate_ids(create_initial_state(via_final)), ("A", "B"))

    def test_occupied_base_and_base_at_current_node_remain_candidates_without_entry(self) -> None:
        state = create_initial_state(explicit_entry_v1())
        start_move(state, "P2", Move("N1"))
        advance_time(state)
        start_enter_base(state, "P2", EnterBase("A"))
        start_services(state)
        self.assertEqual(self.candidate_ids(state), ("A", "B"))
        start_move(state, "P1", Move("N1"))
        advance_time(state)
        before = deepcopy(state)
        self.assertEqual(self.candidate_ids(state), ("A", "B"))
        self.assertEqual(state, before)
        self.assertEqual(state.bases["A"].occupant, "P2")
        self.assertNotIn("P1", state.bases["A"].queue)

    def test_candidates_do_not_predict_completion_before_deadline(self) -> None:
        state = create_initial_state(replace(grid_v1(), deadline=1))
        self.assertEqual(self.candidate_ids(state), ("A", "B"))
        advance_time(state)
        self.assertEqual(self.candidate_ids(state), ())


if __name__ == "__main__":
    unittest.main()
