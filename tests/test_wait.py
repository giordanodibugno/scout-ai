"""Test generati con AI a supporto della verifica dell'attesa volontaria.

Verificano disponibilita al minuto successivo, distinzione dalla coda e
rifiuto delle azioni non ammesse senza modificare lo stato. I gruppi atomici
di decisioni saranno verificati insieme al turno completo.
"""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.domain import (
    EventKind, GameEvent, GameState, GameStatus, Move, PatrolMode, Travel, Wait,
    create_initial_state,
)
from scout_ai.scenarios import deterministic_v1
from scout_ai.simulator import advance_time, start_move, start_services, start_wait


class WaitTests(unittest.TestCase):
    def assert_wait_rejected(self, state: GameState, patrol_id: str) -> None:
        before = deepcopy(state)
        with self.assertRaises(ValueError):
            start_wait(state, patrol_id, Wait())
        self.assertEqual(state, before)

    def test_wait_only_changes_next_decision_time_and_records_event(self) -> None:
        state = create_initial_state(deterministic_v1())
        expected = deepcopy(state)
        expected.patrols["P1"].next_decision_time = 1
        expected.events.append(GameEvent(
            time=0, kind=EventKind.WAIT_STARTED, patrol_id="P1", origin="S",
        ))
        start_wait(state, "P1", Wait())
        self.assertEqual(state, expected)

    def test_wait_prevents_another_action_until_next_minute(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_wait(state, "P1", Wait())
        self.assert_wait_rejected(state, "P1")
        before = deepcopy(state)
        with self.assertRaises(ValueError):
            start_move(state, "P1", Move("A"))
        self.assertEqual(state, before)
        advance_time(state)
        self.assertEqual(state.time, 1)
        self.assertEqual(state.patrols["P1"].location, "S")
        self.assertEqual(state.patrols["P1"].mode, PatrolMode.IDLE)
        start_move(state, "P1", Move("A"))
        self.assertEqual(state.patrols["P1"].location, Travel("S", "A", 2))

    def test_other_patrols_can_act_while_one_waits(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_wait(state, "P1", Wait())
        start_move(state, "P2", Move("A"))
        self.assertEqual(state.time, 0)
        advance_time(state)
        start_services(state)
        self.assertEqual(state.patrols["P1"].location, "S")
        self.assertEqual(state.patrols["P1"].mode, PatrolMode.IDLE)
        self.assertIsNone(state.patrols["P1"].queue_arrival_time)
        self.assertEqual(state.bases["A"].occupant, "P2")
        self.assertEqual(state.patrols["P2"].mode, PatrolMode.SERVING)
        start_wait(state, "P1", Wait())
        self.assertEqual(state.patrols["P1"].next_decision_time, 2)

    def test_wait_at_completed_base_keeps_resources_and_does_not_block_service(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P1", Move("A"))
        start_move(state, "P2", Move("A"))
        advance_time(state)
        start_services(state)
        advance_time(state)
        advance_time(state)
        expected = deepcopy(state)
        expected.patrols["P1"].next_decision_time = 4
        expected.events.append(GameEvent(
            time=3, kind=EventKind.WAIT_STARTED, patrol_id="P1", origin="A",
        ))
        start_wait(state, "P1", Wait())
        self.assertEqual(state, expected)
        start_services(state)
        self.assertEqual(state.bases["A"].occupant, "P2")
        self.assertEqual(state.bases["A"].queue, [])
        self.assertIsNone(state.patrols["P1"].queue_arrival_time)
        advance_time(state)
        self.assertEqual(state.patrols["P1"].inventory, {"token"})
        self.assertEqual(state.patrols["P1"].completed_bases, {"A"})
        start_move(state, "P1", Move("S"))
        self.assertEqual(state.patrols["P1"].location, Travel("A", "S", 5))

    def test_busy_completed_or_inconsistently_located_patrol_cannot_wait(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P1", Move("A"))
        self.assert_wait_rejected(state, "P1")
        inconsistent = deepcopy(state)
        inconsistent.patrols["P1"].mode = PatrolMode.IDLE
        self.assert_wait_rejected(inconsistent, "P1")
        advance_time(state)
        self.assert_wait_rejected(state, "P1")
        start_services(state)
        self.assert_wait_rejected(state, "P1")

        final_state = create_initial_state(deterministic_v1())
        patrol = final_state.patrols["P1"]
        patrol.completed_bases = {"A", "B"}
        patrol.inventory = {"token", "map"}
        start_move(final_state, "P1", Move("F"))
        advance_time(final_state)
        start_services(final_state)
        advance_time(final_state)
        advance_time(final_state)
        self.assertEqual(final_state.status, GameStatus.RUNNING)
        self.assertEqual(patrol.mode, PatrolMode.COMPLETED)
        self.assert_wait_rejected(final_state, "P1")
        patrol.mode = PatrolMode.IDLE
        self.assert_wait_rejected(final_state, "P1")

    def test_repeated_waits_can_reach_timeout_without_entering_queues(self) -> None:
        state = create_initial_state(replace(deterministic_v1(), deadline=2))
        for time in (0, 1):
            start_wait(state, "P1", Wait())
            self.assertEqual(state.time, time)
            self.assertEqual(state.patrols["P1"].next_decision_time, time + 1)
            advance_time(state)
        self.assertEqual(state.status, GameStatus.TIMED_OUT)
        self.assertEqual(state.ended_at, 2)
        self.assertEqual(state.patrols["P1"].location, "S")
        self.assertEqual(state.patrols["P1"].mode_before_timeout, PatrolMode.IDLE)
        self.assertTrue(all(not base.queue and base.occupant is None
                            for base in state.bases.values()))
        self.assert_wait_rejected(state, "P1")

    def test_unknown_patrol_and_wait_at_deadline_are_rejected(self) -> None:
        state = create_initial_state(deterministic_v1())
        self.assert_wait_rejected(state, "P5")
        for time in (20, 21):
            with self.subTest(time=time):
                state.time = time
                self.assert_wait_rejected(state, "P1")

    def test_move_cannot_be_passed_as_a_wait_action(self) -> None:
        state = create_initial_state(deterministic_v1())
        before = deepcopy(state)
        with self.assertRaises(ValueError):
            start_wait(state, "P1", Move("A"))
        self.assertEqual(state, before)


if __name__ == "__main__":
    unittest.main()
