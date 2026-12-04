"""Test generati con AI a supporto della verifica della cronologia del motore.

Controllano fatti effettivi, ordine temporale, rifiuti senza eventi e timeout.
La traccia completa e confrontata con SPEC.md in test_service_completion.py.
Non costituiscono una prova generale di correttezza o un modulo di metriche.
"""

from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import unittest

from scout_ai.domain import (
    Edge, EventKind, GameEvent, Move, PatrolMode, Wait, create_initial_state,
)
from scout_ai.scenarios import deterministic_v1
from scout_ai.simulator import advance_time, start_move, start_services, start_wait, step


class EventTests(unittest.TestCase):
    def test_initial_history_is_empty_independent_and_events_are_immutable(self) -> None:
        config = deterministic_v1()
        first = create_initial_state(config)
        second = create_initial_state(config)
        self.assertEqual(first.events, [])
        self.assertIsNot(first.events, second.events)
        start_wait(first, "P1", Wait())
        self.assertEqual(second.events, [])
        with self.assertRaises(FrozenInstanceError):
            first.events[0].time = 99

    def test_move_arrival_queue_and_service_have_exact_times_and_no_duplicates(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P1", Move("A"))
        self.assertEqual(state.events, [GameEvent(
            time=0, kind=EventKind.MOVE_STARTED, patrol_id="P1",
            origin="S", destination="A",
        )])
        advance_time(state)
        self.assertEqual(state.events[1:], [
            GameEvent(1, EventKind.ARRIVED, "P1", origin="S", destination="A"),
            GameEvent(1, EventKind.QUEUE_ENTERED, "P1", base_id="A"),
        ])
        start_services(state)
        self.assertEqual(state.events[-1], GameEvent(
            1, EventKind.SERVICE_STARTED, "P1", base_id="A",
        ))
        before = list(state.events)
        start_services(state)
        advance_time(state)
        self.assertEqual(state.events, before)
        advance_time(state)
        self.assertEqual(state.events[-1], GameEvent(
            3, EventKind.SERVICE_COMPLETED, "P1", base_id="A",
        ))
        start_move(state, "P1", Move("S"))
        advance_time(state)
        self.assertEqual(state.events[-1], GameEvent(
            4, EventKind.ARRIVED, "P1", origin="A", destination="S",
        ))
        self.assertEqual(sum(event.kind == EventKind.QUEUE_ENTERED
                             for event in state.events), 1)

    def test_wait_records_its_start_without_queue_or_service_events(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_wait(state, "P1", Wait())
        self.assertEqual(state.time, 0)
        self.assertEqual(state.events, [GameEvent(
            0, EventKind.WAIT_STARTED, "P1", origin="S",
        )])
        advance_time(state)
        self.assertEqual(len(state.events), 1)
        start_wait(state, "P1", Wait())
        self.assertEqual(state.events[-1], GameEvent(
            1, EventKind.WAIT_STARTED, "P1", origin="S",
        ))

    def test_rejected_actions_and_groups_leave_even_existing_history_unchanged(self) -> None:
        state = create_initial_state(deterministic_v1())
        decisions = {"P1": Move("A"), "P2": Move("B"),
                     "P3": Wait(), "P4": Move("F")}
        before = deepcopy(state)
        with self.assertRaises(ValueError):
            step(state, decisions)
        self.assertEqual(state, before)
        start_wait(state, "P1", Wait())
        before = deepcopy(state)
        for action in (lambda: start_move(state, "P1", Move("A")),
                       lambda: start_wait(state, "P1", Wait()),
                       lambda: step(state, {"P2": Move("A")})):
            with self.assertRaises(ValueError):
                action()
            self.assertEqual(state, before)

    def test_simultaneous_completions_precede_arrivals_then_decisions_and_services(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P1", Move("B"))
        advance_time(state)
        start_services(state)
        start_move(state, "P2", Move("A"))
        advance_time(state)
        start_services(state)
        advance_time(state)
        start_move(state, "P3", Move("B"))
        advance_time(state)
        self.assertEqual([event for event in state.events if event.time == 4], [
            GameEvent(4, EventKind.SERVICE_COMPLETED, "P2", base_id="A"),
            GameEvent(4, EventKind.SERVICE_COMPLETED, "P1", base_id="B"),
            GameEvent(4, EventKind.ARRIVED, "P3", origin="S", destination="B"),
            GameEvent(4, EventKind.QUEUE_ENTERED, "P3", base_id="B"),
        ])
        start_move(state, "P1", Move("S"))
        start_services(state)
        self.assertEqual(state.events[-2:], [
            GameEvent(4, EventKind.MOVE_STARTED, "P1", origin="B", destination="S"),
            GameEvent(4, EventKind.SERVICE_STARTED, "P3", base_id="B"),
        ])

    def test_timeout_records_each_incomplete_patrol_then_closure_once(self) -> None:
        config = replace(deterministic_v1(), deadline=2, edges=(
            Edge("S", "A", 3), Edge("S", "B", 1), Edge("S", "F", 1),
        ))
        state = create_initial_state(config)
        state.patrols = dict(reversed(list(state.patrols.items())))
        step(state, {"P1": Move("A"), "P2": Move("B"),
                     "P3": Wait(), "P4": Move("B")})
        step(state, {"P3": Wait()})
        self.assertEqual({key: patrol.mode_before_timeout
                          for key, patrol in state.patrols.items()}, {
            "P1": PatrolMode.TRAVELING, "P2": PatrolMode.SERVING,
            "P3": PatrolMode.IDLE, "P4": PatrolMode.QUEUED,
        })
        self.assertEqual(state.events[-5:], [
            GameEvent(2, EventKind.PATROL_TIMED_OUT, "P1"),
            GameEvent(2, EventKind.PATROL_TIMED_OUT, "P2"),
            GameEvent(2, EventKind.PATROL_TIMED_OUT, "P3"),
            GameEvent(2, EventKind.PATROL_TIMED_OUT, "P4"),
            GameEvent(2, EventKind.GAME_TIMED_OUT),
        ])
        before = deepcopy(state)
        start_services(state)
        for action in (lambda: step(state, {}), lambda: advance_time(state),
                       lambda: start_move(state, "P1", Move("A")),
                       lambda: start_wait(state, "P3", Wait())):
            with self.assertRaises(ValueError):
                action()
        self.assertEqual(state, before)
        self.assertFalse(any(event.kind == EventKind.SERVICE_COMPLETED
                             for event in state.events))

    def test_completion_at_deadline_is_recorded_before_timeout(self) -> None:
        state = create_initial_state(replace(deterministic_v1(), deadline=3))
        start_move(state, "P1", Move("A"))
        advance_time(state)
        start_services(state)
        advance_time(state)
        advance_time(state)
        self.assertEqual([event.kind for event in state.events if event.time == 3], [
            EventKind.SERVICE_COMPLETED,
            *([EventKind.PATROL_TIMED_OUT] * 4),
            EventKind.GAME_TIMED_OUT,
        ])
        self.assertEqual(state.patrols["P1"].inventory, {"token"})


if __name__ == "__main__":
    unittest.main()
