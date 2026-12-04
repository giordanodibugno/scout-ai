"""Test generati con AI a supporto della verifica dell'avvio delle prove.

Verificano ordine di servizio, capacita uno, durata prevista e consumo degli
oggetti all'ingresso. Non verificano ancora completamenti o timeout.
"""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.domain import Move, PatrolMode, create_initial_state
from scout_ai.scenarios import deterministic_v1
from scout_ai.simulator import advance_time, start_move, start_services


class ServiceStartTests(unittest.TestCase):
    def test_first_minute_matches_manual_example(self) -> None:
        state = create_initial_state(deterministic_v1())
        for patrol_id, destination in (
            ("P4", "B"), ("P2", "A"), ("P3", "B"), ("P1", "A")
        ):
            start_move(state, patrol_id, Move(destination))
        advance_time(state)
        start_services(state)

        self.assertEqual(state.time, 1)
        for base_id, occupant, waiting, end_time in (
            ("A", "P1", "P2", 3), ("B", "P3", "P4", 4)
        ):
            with self.subTest(base=base_id):
                base = state.bases[base_id]
                patrol = state.patrols[occupant]
                self.assertEqual(base.occupant, occupant)
                self.assertEqual(base.queue, [waiting])
                self.assertEqual(patrol.location, base_id)
                self.assertEqual(patrol.mode, PatrolMode.SERVING)
                self.assertEqual(patrol.service_end_time, end_time)
                self.assertEqual(patrol.queue_arrival_time, 1)
                self.assertFalse(patrol.inventory)
                self.assertFalse(patrol.completed_bases)
                self.assertEqual(state.patrols[waiting].mode, PatrolMode.QUEUED)
                self.assertIsNone(state.patrols[waiting].service_end_time)
        self.assertIsNone(state.bases["F"].occupant)
        self.assertEqual(state.bases["F"].queue, [])
        before = deepcopy(state)
        with self.assertRaises(ValueError):
            start_move(state, "P1", Move("S"))
        self.assertEqual(state, before)

    def test_empty_bases_leave_state_unchanged(self) -> None:
        state = create_initial_state(deterministic_v1())
        before = deepcopy(state)
        start_services(state)
        self.assertEqual(state, before)

    def test_occupied_base_does_not_restart_or_accept_a_second_patrol(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P4", Move("B"))
        advance_time(state)
        start_services(state)
        start_move(state, "P1", Move("B"))
        advance_time(state)
        before = deepcopy(state)
        start_services(state)
        self.assertEqual(state, before)
        self.assertEqual(state.bases["B"].occupant, "P4")
        self.assertEqual(state.bases["B"].queue, ["P1"])
        self.assertEqual(state.patrols["P4"].service_end_time, 4)

    def test_first_arrival_is_served_before_a_later_smaller_id(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P4", Move("B"))
        advance_time(state)
        start_move(state, "P1", Move("B"))
        advance_time(state)
        start_services(state)
        self.assertEqual(state.bases["B"].occupant, "P4")
        self.assertEqual(state.bases["B"].queue, ["P1"])
        self.assertEqual(state.patrols["P4"].service_end_time, 5)

    def test_final_consumes_token_once_and_keeps_map_without_completing(self) -> None:
        state = create_initial_state(deterministic_v1())
        patrol = state.patrols["P1"]
        patrol.completed_bases = {"A", "B"}
        patrol.inventory = {"token", "map"}
        start_move(state, "P1", Move("F"))
        advance_time(state)
        self.assertEqual(patrol.inventory, {"token", "map"})
        start_services(state)
        self.assertEqual(state.bases["F"].occupant, "P1")
        self.assertEqual(state.bases["F"].queue, [])
        self.assertEqual(patrol.mode, PatrolMode.SERVING)
        self.assertEqual(patrol.inventory, {"map"})
        self.assertEqual(patrol.service_end_time, 3)
        self.assertEqual(patrol.completed_bases, {"A", "B"})
        self.assertIsNone(patrol.finish_time)
        before = deepcopy(state)
        start_services(state)
        self.assertEqual(state, before)

    def test_requirements_are_rechecked_before_any_service_starts(self) -> None:
        for missing in ("A", "B", "token", "map", "not_completed"):
            with self.subTest(missing=missing):
                state = create_initial_state(deterministic_v1())
                patrol = state.patrols["P1"]
                patrol.completed_bases = {"A", "B"}
                patrol.inventory = {"token", "map"}
                start_move(state, "P1", Move("F"))
                start_move(state, "P2", Move("A"))
                advance_time(state)
                if missing in {"A", "B"}:
                    patrol.completed_bases.remove(missing)
                elif missing in {"token", "map"}:
                    patrol.inventory.remove(missing)
                else:
                    patrol.completed_bases.add("F")
                before = deepcopy(state)
                with self.assertRaises(ValueError):
                    start_services(state)
                self.assertEqual(state, before)

    def test_no_service_starts_at_or_after_deadline(self) -> None:
        for time in (20, 21):
            with self.subTest(time=time):
                state = create_initial_state(deterministic_v1())
                state.time = 19
                start_move(state, "P1", Move("A"))
                advance_time(state)
                state.time = time
                before = deepcopy(state)
                start_services(state)
                self.assertEqual(state, before)

    def test_service_may_start_before_deadline_even_if_it_would_end_after(self) -> None:
        state = create_initial_state(deterministic_v1())
        state.time = 18
        start_move(state, "P1", Move("A"))
        advance_time(state)
        start_services(state)
        self.assertEqual(state.time, 19)
        self.assertEqual(state.bases["A"].occupant, "P1")
        self.assertEqual(state.patrols["P1"].service_end_time, 21)
        self.assertFalse(state.patrols["P1"].completed_bases)

    def test_unsupported_capacity_is_rejected_without_changes(self) -> None:
        config = deterministic_v1()
        config = replace(config, bases=(replace(config.bases[0], capacity=2),
                                        *config.bases[1:]))
        state = create_initial_state(config)
        before = deepcopy(state)
        with self.assertRaises(NotImplementedError):
            start_services(state)
        self.assertEqual(state, before)


if __name__ == "__main__":
    unittest.main()
