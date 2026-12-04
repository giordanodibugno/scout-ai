"""Test generati con AI a supporto della verifica del turno completo.

Verificano copertura delle pattuglie abilitate, rifiuto senza effetti di gruppi
non validi, ordine degli eventi e indipendenza dall'ordine dei dizionari.
Le decisioni sono prescritte: non viene implementata una politica AI.
"""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.domain import (
    GameState, GameStatus, Move, PatrolMode, Travel, Wait, create_initial_state,
)
from scout_ai.scenarios import deterministic_v1
from scout_ai.simulator import ready_patrol_ids, start_wait, step


class TurnTests(unittest.TestCase):
    def assert_turn_rejected(self, state: GameState, decisions) -> None:
        before = deepcopy(state)
        with self.assertRaises(ValueError):
            step(state, decisions)
        self.assertEqual(state, before)

    def test_ready_ids_are_sorted_and_query_does_not_change_state(self) -> None:
        state = create_initial_state(deterministic_v1())
        state.patrols = dict(reversed(list(state.patrols.items())))
        before = deepcopy(state)
        self.assertEqual(ready_patrol_ids(state), ("P1", "P2", "P3", "P4"))
        self.assertEqual(state, before)
        start_wait(state, "P2", Wait())
        self.assertEqual(ready_patrol_ids(state), ("P1", "P3", "P4"))

    def test_turn_returns_at_next_decision_boundary_in_specification_order(self) -> None:
        state = create_initial_state(deterministic_v1())
        step(state, {"P1": Move("A"), "P2": Move("A"),
                     "P3": Move("B"), "P4": Move("B")})
        self.assertEqual(state.time, 1)
        self.assertEqual(state.bases["A"].queue, ["P1", "P2"])
        self.assertEqual(state.bases["B"].queue, ["P3", "P4"])
        self.assertTrue(all(base.occupant is None for base in state.bases.values()))
        self.assertEqual(ready_patrol_ids(state), ())

        step(state, {})
        self.assertEqual(state.time, 2)
        self.assertEqual(state.bases["A"].occupant, "P1")
        self.assertEqual(state.patrols["P1"].service_end_time, 3)
        self.assertEqual(state.bases["B"].occupant, "P3")
        self.assertEqual(state.patrols["P3"].service_end_time, 4)

        step(state, {})
        self.assertEqual(state.time, 3)
        self.assertEqual(ready_patrol_ids(state), ("P1",))
        self.assertEqual(state.patrols["P1"].inventory, {"token"})
        self.assertIsNone(state.bases["A"].occupant)
        self.assert_turn_rejected(state, {"P1": Move("F")})
        step(state, {"P1": Move("S")})
        self.assertEqual(state.time, 4)
        self.assertEqual(state.patrols["P1"].location, "S")
        self.assertEqual(state.bases["A"].occupant, "P2")
        self.assertEqual(state.patrols["P2"].service_end_time, 5)
        self.assertEqual(ready_patrol_ids(state), ("P1", "P3"))

    def test_moves_and_waits_can_share_a_turn(self) -> None:
        state = create_initial_state(deterministic_v1())
        step(state, {"P1": Wait(), "P2": Move("A"), "P3": Wait(), "P4": Wait()})
        self.assertEqual(state.time, 1)
        self.assertEqual(ready_patrol_ids(state), ("P1", "P3", "P4"))
        self.assertEqual(state.patrols["P1"].location, "S")
        self.assertEqual(state.patrols["P1"].next_decision_time, 1)
        self.assertEqual(state.patrols["P2"].mode, PatrolMode.QUEUED)
        step(state, {"P1": Wait(), "P3": Wait(), "P4": Wait()})
        self.assertEqual(state.time, 2)
        self.assertEqual(state.bases["A"].occupant, "P2")
        self.assertEqual(state.patrols["P1"].next_decision_time, 2)
        self.assertIsNone(state.patrols["P1"].queue_arrival_time)

    def test_missing_decisions_do_not_apply_other_valid_actions(self) -> None:
        state = create_initial_state(deterministic_v1())
        self.assert_turn_rejected(state, {})
        self.assert_turn_rejected(state, {"P1": Move("A"), "P2": Move("B"), "P3": Wait()})

    def test_extra_unknown_and_occupied_patrol_decisions_are_rejected(self) -> None:
        state = create_initial_state(deterministic_v1())
        decisions = {patrol_id: Move("A") for patrol_id in state.patrols}
        self.assert_turn_rejected(state, {**decisions, "P5": Wait()})
        step(state, decisions)
        self.assertEqual(ready_patrol_ids(state), ())
        self.assert_turn_rejected(state, {"P1": Wait()})
        self.assertIsNone(state.bases["A"].occupant)

    def test_patrol_already_waiting_cannot_decide_again_in_current_minute(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_wait(state, "P1", Wait())
        decisions = {"P2": Wait(), "P3": Wait(), "P4": Wait()}
        self.assert_turn_rejected(state, {"P1": Wait(), **decisions})
        step(state, decisions)
        self.assertEqual(state.time, 1)
        self.assertEqual(ready_patrol_ids(state), ("P1", "P2", "P3", "P4"))

    def test_invalid_last_action_leaves_all_state_unchanged(self) -> None:
        for invalid_action in (Move("F"), Move("X"), Move("S"), None, "wait"):
            with self.subTest(action=invalid_action):
                state = create_initial_state(deterministic_v1())
                decisions = {"P1": Move("A"), "P2": Move("B"),
                             "P3": Wait(), "P4": invalid_action}
                self.assert_turn_rejected(state, decisions)
                self.assertEqual(state.patrols["P1"].location, "S")
                self.assertEqual(state.patrols["P3"].next_decision_time, 0)

    def test_dictionary_order_does_not_change_turn_results(self) -> None:
        first = create_initial_state(deterministic_v1())
        second = create_initial_state(deterministic_v1())
        second.patrols = dict(reversed(list(second.patrols.items())))
        decisions = {"P1": Move("A"), "P2": Move("A"),
                     "P3": Move("B"), "P4": Move("B")}
        step(first, decisions)
        step(second, dict(reversed(list(decisions.items()))))
        self.assertEqual(first, second)
        step(first, {})
        step(second, {})
        self.assertEqual(first, second)

    def test_all_waiting_turns_reach_timeout_and_cannot_continue(self) -> None:
        state = create_initial_state(replace(deterministic_v1(), deadline=2))
        decisions = {patrol_id: Wait() for patrol_id in state.patrols}
        step(state, decisions)
        step(state, decisions)
        self.assertEqual(state.time, 2)
        self.assertEqual(state.status, GameStatus.TIMED_OUT)
        self.assertEqual(state.ended_at, 2)
        self.assertEqual(ready_patrol_ids(state), ())
        for patrol in state.patrols.values():
            self.assertEqual(patrol.location, "S")
            self.assertEqual(patrol.mode, PatrolMode.TIMED_OUT)
            self.assertEqual(patrol.mode_before_timeout, PatrolMode.IDLE)
        self.assert_turn_rejected(state, {})

    def test_turn_cannot_start_at_or_after_deadline(self) -> None:
        state = create_initial_state(deterministic_v1())
        for time in (20, 21):
            with self.subTest(time=time):
                state.time = time
                self.assertEqual(ready_patrol_ids(state), ())
                self.assert_turn_rejected(state, {})


if __name__ == "__main__":
    unittest.main()
