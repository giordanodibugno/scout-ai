"""Test generati con AI per uscita dalla fila, precedenza e contabilità dei tempi."""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.decisions import choose_nearest_base
from scout_ai.domain import EnterBase, EventKind, LeaveQueue, Move, Wait, create_initial_state
from scout_ai.evaluation import evaluate_game
from scout_ai.runner import run_game
from scout_ai.scenarios import deterministic_v1, grid_v1
from scout_ai.simulator import ready_patrol_ids, step


def scenario():
    config = grid_v1()
    bases = tuple(replace(b, duration=3) if b.base_id == "A" else b for b in config.bases)
    return replace(config, bases=bases, deadline=9)


def waiting_game():
    state = create_initial_state(scenario())
    for action in (Move("N3"), Move("N6"), EnterBase("A")):
        step(state, {pid: action for pid in state.patrols})
    return state


class QueueExitTests(unittest.TestCase):
    def test_exit_before_next_service_and_rejoin_behind_remaining_patrols(self):
        state = waiting_game()
        step(state, {})
        step(state, {})
        step(state, {"P1": Wait(), "P2": LeaveQueue("A", Move("N3"))})
        self.assertEqual(state.bases["A"].occupant, "P3")
        self.assertEqual(state.bases["A"].queue, ["P4"])
        self.assertEqual([(e.kind, e.time) for e in state.events if e.patrol_id == "P2"
                          and e.time == 5], [(EventKind.QUEUE_LEFT, 5), (EventKind.MOVE_STARTED, 5)])
        self.assertEqual(state.patrols["P2"].location, "N3")
        self.assertIsNone(state.patrols["P2"].queue_arrival_time)
        self.assertFalse(state.patrols["P2"].inventory)
        self.assertFalse(state.patrols["P2"].completed_bases)
        step(state, {"P1": Wait(), "P2": Move("N6")})
        step(state, {"P1": Wait(), "P2": EnterBase("A")})
        self.assertEqual(state.bases["A"].queue, ["P4", "P2"])
        step(state, {pid: Wait() for pid in ready_patrol_ids(state)})
        metrics = next(p for p in evaluate_game(state).patrols if p.patrol_id == "P2")
        self.assertEqual(metrics.queue_wait_time, 5)  # [2,5) and [7,9)
        self.assertEqual(metrics.travel_time, 4)
        self.assertEqual(metrics.service_time, 0)

    def test_invalid_queued_decisions_are_atomic(self):
        state = waiting_game()
        for pid, invalid in (("P1", LeaveQueue("A", Wait())),  # Already serving.
                             ("P4", LeaveQueue("B", Wait())),
                             ("P4", LeaveQueue("A", Move("N2")))):
            before = deepcopy(state)
            with self.assertRaises(ValueError):
                step(state, {"P2": LeaveQueue("A", Move("N3")), pid: invalid})
            self.assertEqual(state, before)
        automatic = create_initial_state(deterministic_v1())
        step(automatic, {pid: Move("A") for pid in automatic.patrols})
        with self.assertRaises(ValueError):
            step(automatic, {"P2": LeaveQueue("A", Move("S"))})

    def test_runner_redirects_before_entry_or_after_three_minutes_in_queue(self):
        config = scenario()
        base_b = next(b for b in config.bases if b.base_id == "B")
        for redirect_time in (2, 5):
            def reconsider(state, pid, base):
                if pid == "P2" and base.base_id == "A" and state.time == redirect_time:
                    return base_b
                return None

            state = run_game(config, choose_nearest_base, reconsider=reconsider)
            events = [e for e in state.events if e.patrol_id == "P2"]
            self.assertEqual([e.time for e in events if e.kind == EventKind.QUEUE_LEFT],
                             [] if redirect_time == 2 else [5])
            self.assertTrue(any(e.kind == EventKind.MOVE_STARTED and e.origin == "N6"
                                and e.time == redirect_time for e in events))
            metrics = next(p for p in evaluate_game(state).patrols if p.patrol_id == "P2")
            if redirect_time == 5:
                self.assertEqual(metrics.queue_wait_time, 3)
