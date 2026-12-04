"""Test generati con AI a supporto della verifica di fine partita e timeout.

Controllano esito, istante di chiusura, condizione precedente delle pattuglie
incomplete e stato invariato dopo la chiusura tramite le funzioni del motore.
"""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.domain import (
    Edge, GameState, GameStatus, Move, PatrolMode, Travel, Wait, create_initial_state,
)
from scout_ai.scenarios import deterministic_v1
from scout_ai.simulator import (
    advance_time, ready_patrol_ids, start_move, start_services, start_wait, step,
)


class GameEndTests(unittest.TestCase):
    def assert_closed_state_is_protected(self, state: GameState) -> None:
        before = deepcopy(state)
        self.assertEqual(ready_patrol_ids(state), ())
        for _ in range(2):
            with self.assertRaises(ValueError):
                step(state, {})
            self.assertEqual(state, before)
            with self.assertRaises(ValueError):
                advance_time(state)
            self.assertEqual(state, before)
            with self.assertRaises(ValueError):
                start_move(state, "P1", Move("S"))
            self.assertEqual(state, before)
            with self.assertRaises(ValueError):
                start_wait(state, "P1", Wait())
            self.assertEqual(state, before)
            start_services(state)
            self.assertEqual(state, before)

    def test_timeout_preserves_all_unfinished_patrol_conditions(self) -> None:
        config = replace(
            deterministic_v1(), deadline=2,
            edges=(Edge("S", "A", 1), Edge("S", "B", 3), Edge("S", "F", 1)),
        )
        state = create_initial_state(config)
        start_move(state, "P1", Move("A"))
        start_move(state, "P2", Move("A"))
        start_move(state, "P3", Move("B"))
        advance_time(state)
        start_services(state)
        advance_time(state)

        self.assertEqual(state.time, 2)
        self.assertEqual(state.ended_at, 2)
        self.assertEqual(state.status, GameStatus.TIMED_OUT)
        previous_modes = {
            "P1": PatrolMode.SERVING, "P2": PatrolMode.QUEUED,
            "P3": PatrolMode.TRAVELING, "P4": PatrolMode.IDLE,
        }
        for patrol_id, previous_mode in previous_modes.items():
            patrol = state.patrols[patrol_id]
            self.assertEqual(patrol.mode, PatrolMode.TIMED_OUT)
            self.assertEqual(patrol.mode_before_timeout, previous_mode)
            self.assertIsNone(patrol.finish_time)
            self.assertFalse(patrol.completed_bases)
            self.assertFalse(patrol.inventory)
        self.assertEqual(state.patrols["P1"].location, "A")
        self.assertEqual(state.patrols["P1"].service_end_time, 3)
        self.assertEqual(state.patrols["P2"].location, "A")
        self.assertEqual(state.patrols["P2"].queue_arrival_time, 1)
        self.assertEqual(state.patrols["P3"].location, Travel("S", "B", 3))
        self.assertEqual(state.patrols["P4"].location, "S")
        self.assertEqual(state.bases["A"].occupant, "P1")
        self.assertEqual(state.bases["A"].queue, ["P2"])
        self.assert_closed_state_is_protected(state)

    def test_success_closes_before_deadline_and_freezes_state(self) -> None:
        config = replace(deterministic_v1(), patrol_ids=("P1",))
        state = create_initial_state(config)
        patrol = state.patrols["P1"]
        # Set up a patrol that already has both prerequisites for F.
        patrol.completed_bases = {"A", "B"}
        patrol.inventory = {"token", "map"}
        start_move(state, "P1", Move("F"))
        advance_time(state)
        start_services(state)
        advance_time(state)
        self.assertEqual(state.status, GameStatus.RUNNING)
        self.assertIsNone(state.ended_at)
        advance_time(state)
        self.assertEqual(state.time, 3)
        self.assertEqual(state.status, GameStatus.COMPLETED)
        self.assertEqual(state.ended_at, 3)
        self.assertEqual(patrol.finish_time, 3)
        self.assertEqual(patrol.mode, PatrolMode.COMPLETED)
        self.assertIsNone(patrol.mode_before_timeout)
        self.assert_closed_state_is_protected(state)

    def test_one_completed_patrol_does_not_close_game(self) -> None:
        state = create_initial_state(deterministic_v1())
        patrol = state.patrols["P1"]
        patrol.completed_bases = {"A", "B"}
        patrol.inventory = {"token", "map"}
        start_move(state, "P1", Move("F"))
        advance_time(state)
        start_services(state)
        advance_time(state)
        advance_time(state)
        self.assertEqual(patrol.mode, PatrolMode.COMPLETED)
        self.assertEqual(state.status, GameStatus.RUNNING)
        self.assertIsNone(state.ended_at)
        advance_time(state)
        self.assertEqual(state.time, 4)
        for patrol_id in ("P2", "P3", "P4"):
            self.assertEqual(state.patrols[patrol_id].mode, PatrolMode.IDLE)
            self.assertIsNone(state.patrols[patrol_id].mode_before_timeout)

    def test_nonfinal_completion_at_deadline_awards_reward_before_timeout(self) -> None:
        state = create_initial_state(replace(deterministic_v1(), deadline=3))
        start_move(state, "P1", Move("A"))
        start_move(state, "P2", Move("A"))
        advance_time(state)
        start_services(state)
        advance_time(state)
        advance_time(state)
        patrol = state.patrols["P1"]
        self.assertEqual(state.status, GameStatus.TIMED_OUT)
        self.assertEqual(state.ended_at, 3)
        self.assertEqual(patrol.mode, PatrolMode.TIMED_OUT)
        self.assertEqual(patrol.mode_before_timeout, PatrolMode.IDLE)
        self.assertEqual(patrol.completed_bases, {"A"})
        self.assertEqual(patrol.inventory, {"token"})
        self.assertIsNone(patrol.service_end_time)
        self.assertIsNone(patrol.finish_time)
        self.assertIsNone(state.bases["A"].occupant)
        self.assertEqual(state.bases["A"].queue, ["P2"])
        self.assertEqual(state.patrols["P2"].mode_before_timeout, PatrolMode.QUEUED)
        self.assertIsNone(state.patrols["P2"].service_end_time)
        self.assert_closed_state_is_protected(state)


if __name__ == "__main__":
    unittest.main()
