"""Test generati con AI a supporto della verifica degli spostamenti sugli archi.

Controllano partenze, arrivi, ordine delle code e azioni non valide.
Non verificano servizi o gruppi atomici di decisioni; i confini temporali
verificano anche la condizione conservata dopo il timeout.
"""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.domain import Edge, GameState, Move, PatrolMode, Travel, create_initial_state
from scout_ai.scenarios import deterministic_v1
from scout_ai.simulator import advance_time, start_move


class MovementTests(unittest.TestCase):
    def assert_move_rejected(
        self, state: GameState, patrol_id: str, destination: str
    ) -> None:
        before = deepcopy(state)
        with self.assertRaises(ValueError):
            start_move(state, patrol_id, Move(destination))
        self.assertEqual(state, before)

    def test_departure_places_patrol_on_edge_without_advancing_time(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P1", Move("A"))
        self.assertEqual(state.patrols["P1"].location, Travel("S", "A", 1))
        self.assertEqual(state.patrols["P1"].mode, PatrolMode.TRAVELING)
        self.assertEqual(state.time, 0)
        self.assertFalse(state.patrols["P1"].inventory)
        self.assertFalse(state.patrols["P1"].completed_bases)
        for patrol_id in ("P2", "P3", "P4"):
            self.assertEqual(state.patrols[patrol_id].location, "S")
            self.assertEqual(state.patrols[patrol_id].mode, PatrolMode.IDLE)
        self.assertTrue(all(not base.queue and base.occupant is None
                            for base in state.bases.values()))

    def test_edge_can_be_used_in_reverse(self) -> None:
        state = create_initial_state(deterministic_v1())
        state.time = 3
        patrol = state.patrols["P1"]
        patrol.location = "A"
        patrol.completed_bases.add("A")
        patrol.inventory.add("token")
        start_move(state, "P1", Move("S"))
        self.assertEqual(patrol.location, Travel("A", "S", 4))
        self.assertEqual(patrol.inventory, {"token"})
        self.assertEqual(patrol.completed_bases, {"A"})

    def test_arrival_uses_current_time_and_configured_edge_duration(self) -> None:
        config = replace(
            deterministic_v1(),
            edges=(Edge("S", "A", 3), Edge("S", "B", 1), Edge("S", "F", 1)),
        )
        state = create_initial_state(config)
        state.time = 5
        start_move(state, "P1", Move("A"))
        self.assertEqual(state.patrols["P1"].location, Travel("S", "A", 8))
        self.assertEqual(state.time, 5)

    def test_moves_without_an_edge_are_rejected(self) -> None:
        for origin, destination in (("S", "S"), ("S", "X"), ("A", "B")):
            with self.subTest(origin=origin, destination=destination):
                state = create_initial_state(deterministic_v1())
                state.patrols["P1"].location = origin
                self.assert_move_rejected(state, "P1", destination)

    def test_travel_cannot_be_redirected_even_with_inconsistent_idle_mode(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P1", Move("A"))
        self.assert_move_rejected(state, "P1", "B")
        state.patrols["P1"].mode = PatrolMode.IDLE
        self.assert_move_rejected(state, "P1", "B")

    def test_completed_base_cannot_be_visited_again(self) -> None:
        state = create_initial_state(deterministic_v1())
        state.patrols["P1"].completed_bases.add("A")
        self.assert_move_rejected(state, "P1", "A")

    def test_final_requires_both_completed_bases_and_both_items(self) -> None:
        for missing in ("A", "B", "token", "map"):
            with self.subTest(missing=missing):
                state = create_initial_state(deterministic_v1())
                patrol = state.patrols["P1"]
                patrol.completed_bases = {"A", "B"} - {missing}
                patrol.inventory = {"token", "map"} - {missing}
                self.assert_move_rejected(state, "P1", "F")

    def test_departure_for_final_keeps_items_until_service_starts(self) -> None:
        state = create_initial_state(deterministic_v1())
        patrol = state.patrols["P1"]
        patrol.completed_bases = {"A", "B"}
        patrol.inventory = {"token", "map"}
        start_move(state, "P1", Move("F"))
        self.assertEqual(patrol.location, Travel("S", "F", 1))
        self.assertEqual(patrol.mode, PatrolMode.TRAVELING)
        self.assertEqual(patrol.inventory, {"token", "map"})
        self.assertEqual(patrol.completed_bases, {"A", "B"})
        advance_time(state)
        self.assertEqual(patrol.location, "F")
        self.assertEqual(patrol.mode, PatrolMode.QUEUED)
        self.assertEqual(patrol.inventory, {"token", "map"})
        self.assertEqual(patrol.completed_bases, {"A", "B"})

    def test_unavailable_and_completed_patrols_cannot_move(self) -> None:
        state = create_initial_state(deterministic_v1())
        state.patrols["P1"].next_decision_time = 1
        self.assert_move_rejected(state, "P1", "A")
        state.patrols["P1"].next_decision_time = 0
        state.patrols["P1"].finish_time = 0
        self.assert_move_rejected(state, "P1", "A")

    def test_no_departure_at_or_after_deadline(self) -> None:
        for time in (20, 21):
            with self.subTest(time=time):
                state = create_initial_state(deterministic_v1())
                state.time = time
                self.assert_move_rejected(state, "P1", "A")

    def test_unknown_patrol_is_rejected(self) -> None:
        state = create_initial_state(deterministic_v1())
        self.assert_move_rejected(state, "P5", "A")

    def test_arrival_at_base_queues_patrol_without_starting_service(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P1", Move("A"))
        advance_time(state)
        patrol = state.patrols["P1"]
        self.assertEqual(state.time, 1)
        self.assertEqual(patrol.location, "A")
        self.assertEqual(patrol.mode, PatrolMode.QUEUED)
        self.assertEqual(patrol.queue_arrival_time, 1)
        self.assertEqual(state.bases["A"].queue, ["P1"])
        self.assertIsNone(state.bases["A"].occupant)
        self.assertFalse(patrol.inventory)
        self.assertFalse(patrol.completed_bases)
        self.assert_move_rejected(state, "P1", "S")
        advance_time(state)
        self.assertEqual(state.bases["A"].queue, ["P1"])
        self.assertEqual(patrol.queue_arrival_time, 1)

    def test_arrival_at_start_node_allows_an_immediate_new_departure(self) -> None:
        state = create_initial_state(deterministic_v1())
        state.time = 3
        patrol = state.patrols["P1"]
        patrol.location = "A"
        patrol.completed_bases.add("A")
        patrol.inventory.add("token")
        start_move(state, "P1", Move("S"))
        advance_time(state)
        self.assertEqual(state.time, 4)
        self.assertEqual(patrol.location, "S")
        self.assertEqual(patrol.mode, PatrolMode.IDLE)
        self.assertEqual(patrol.next_decision_time, 4)
        self.assertIsNone(patrol.queue_arrival_time)
        self.assertEqual(patrol.inventory, {"token"})
        self.assertTrue(all(not base.queue for base in state.bases.values()))
        start_move(state, "P1", Move("B"))
        self.assertEqual(patrol.location, Travel("S", "B", 5))
        self.assertEqual(patrol.mode, PatrolMode.TRAVELING)

    def test_longer_journey_remains_on_edge_until_exact_arrival_time(self) -> None:
        config = replace(
            deterministic_v1(),
            edges=(Edge("S", "A", 3), Edge("S", "B", 1), Edge("S", "F", 1)),
        )
        state = create_initial_state(config)
        start_move(state, "P1", Move("A"))
        for time in (1, 2):
            advance_time(state)
            self.assertEqual(state.time, time)
            self.assertEqual(state.patrols["P1"].location, Travel("S", "A", 3))
            self.assertEqual(state.patrols["P1"].mode, PatrolMode.TRAVELING)
            self.assertEqual(state.bases["A"].queue, [])
        advance_time(state)
        self.assertEqual(state.patrols["P1"].location, "A")
        self.assertEqual(state.patrols["P1"].mode, PatrolMode.QUEUED)
        self.assertEqual(state.patrols["P1"].queue_arrival_time, 3)

    def test_simultaneous_arrivals_follow_ids_independently_of_iteration_order(self) -> None:
        for reverse_order in (False, True):
            with self.subTest(reverse_order=reverse_order):
                state = create_initial_state(deterministic_v1())
                if reverse_order:
                    state.patrols = dict(reversed(list(state.patrols.items())))
                for patrol_id, destination in (
                    ("P4", "B"), ("P2", "A"), ("P3", "B"), ("P1", "A")
                ):
                    start_move(state, patrol_id, Move(destination))
                advance_time(state)
                self.assertEqual(state.bases["A"].queue, ["P1", "P2"])
                self.assertEqual(state.bases["B"].queue, ["P3", "P4"])
                self.assertEqual(state.bases["F"].queue, [])
                for patrol in state.patrols.values():
                    self.assertEqual(patrol.mode, PatrolMode.QUEUED)
                    self.assertEqual(patrol.queue_arrival_time, 1)
                self.assertTrue(all(base.occupant is None
                                    for base in state.bases.values()))

    def test_earlier_arrival_precedes_later_arrival_with_smaller_id(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P4", Move("B"))
        advance_time(state)
        start_move(state, "P1", Move("B"))
        advance_time(state)
        self.assertEqual(state.bases["B"].queue, ["P4", "P1"])
        self.assertEqual(state.patrols["P4"].queue_arrival_time, 1)
        self.assertEqual(state.patrols["P1"].queue_arrival_time, 2)

    def test_travel_is_processed_at_deadline_without_advancing_beyond_it(self) -> None:
        for duration in (1, 3):
            with self.subTest(duration=duration):
                config = replace(
                    deterministic_v1(),
                    edges=(Edge("S", "A", duration),),
                )
                state = create_initial_state(config)
                state.time = 19
                start_move(state, "P1", Move("A"))
                advance_time(state)
                self.assertEqual(state.time, 20)
                self.assertEqual(state.patrols["P1"].mode, PatrolMode.TIMED_OUT)
                if duration == 1:
                    self.assertEqual(state.patrols["P1"].location, "A")
                    self.assertEqual(state.patrols["P1"].mode_before_timeout, PatrolMode.QUEUED)
                    self.assertEqual(state.patrols["P1"].queue_arrival_time, 20)
                else:
                    self.assertEqual(state.patrols["P1"].location, Travel("S", "A", 22))
                    self.assertEqual(state.patrols["P1"].mode_before_timeout, PatrolMode.TRAVELING)
                    self.assertEqual(state.bases["A"].queue, [])
                before = deepcopy(state)
                with self.assertRaises(ValueError):
                    advance_time(state)
                self.assertEqual(state, before)


if __name__ == "__main__":
    unittest.main()
