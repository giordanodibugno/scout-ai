"""Test generati con AI a supporto della verifica delle metriche per pattuglia.

Confrontano i risultati con il calcolo manuale e con partite costruite per
isolare viaggio, coda, servizio e attesa volontaria, inclusi i timeout.
Verificano anche che valutare una partita non ne modifichi lo stato.
"""

from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import unittest

from scout_ai.demo import run_prescribed_game
from scout_ai.domain import Edge, GameStatus, Move, Wait, create_initial_state
from scout_ai.evaluation import (
    BaseMetrics, PatrolMetrics, evaluate_bases, evaluate_game, evaluate_patrols,
)
from scout_ai.scenarios import deterministic_v1
from scout_ai.simulator import ready_patrol_ids, step


class EvaluationTests(unittest.TestCase):
    def assert_total_time(self, metrics: PatrolMetrics, expected: int) -> None:
        self.assertEqual(metrics.travel_time + metrics.queue_wait_time
                         + metrics.service_time + metrics.voluntary_wait_time, expected)

    def test_manual_trace_has_expected_durations_and_own_finish_times(self) -> None:
        state = run_prescribed_game()
        metrics = evaluate_patrols(state)
        self.assertEqual(metrics, {
            "P1": PatrolMetrics("P1", 5, 2, 7, 0, 14),
            "P2": PatrolMetrics("P2", 5, 6, 7, 0, 18),
            "P3": PatrolMetrics("P3", 5, 0, 7, 0, 12),
            "P4": PatrolMetrics("P4", 5, 4, 7, 0, 16),
        })
        for patrol_id, result in metrics.items():
            self.assert_total_time(result, state.patrols[patrol_id].finish_time)

    def test_repeated_evaluation_preserves_state_and_returns_immutable_values(self) -> None:
        state = run_prescribed_game()
        before = deepcopy(state)
        first = evaluate_patrols(state)
        self.assertEqual(evaluate_patrols(state), first)
        report = evaluate_game(state)
        self.assertEqual(evaluate_game(state), report)
        self.assertIsInstance(report.patrols, tuple)
        self.assertIsInstance(report.bases, tuple)
        with self.assertRaises(FrozenInstanceError):
            first["P1"].travel_time = 99
        with self.assertRaises(FrozenInstanceError):
            report.completed_patrols = 99
        first.clear()
        self.assertEqual(state, before)
        self.assertEqual(len(evaluate_patrols(state)), 4)

    def test_manual_report_matches_completion_queue_and_base_reference_values(self) -> None:
        state = run_prescribed_game()
        report = evaluate_game(state)
        self.assertEqual(report.status, GameStatus.COMPLETED)
        self.assertEqual(report.ended_at, 18)
        self.assertEqual(report.total_patrols, 4)
        self.assertEqual(report.completed_patrols, 4)
        self.assertEqual(report.completion_fraction, 1.0)
        self.assertEqual(report.total_queue_wait_time, 12)
        self.assertEqual(report.mean_queue_wait_time, 3.0)
        self.assertEqual(report.mean_finish_time, 15.0)
        self.assertEqual(report.last_finish_time, 18)
        self.assertEqual(report.finish_time_gap, 6)
        self.assertEqual(report.bases, (
            BaseMetrics("A", 8, 8 / 18),
            BaseMetrics("B", 12, 12 / 18),
            BaseMetrics("F", 8, 8 / 18),
        ))
        self.assertEqual(sum(base.busy_time for base in report.bases),
                         sum(patrol.service_time for patrol in report.patrols))

    def test_base_occupation_counts_only_actual_service_at_deadline_boundaries(self) -> None:
        for deadline, busy_time in ((1, 0), (2, 1), (3, 2)):
            with self.subTest(deadline=deadline):
                state = create_initial_state(replace(deterministic_v1(), deadline=deadline))
                step(state, {patrol_id: Move("A") for patrol_id in state.patrols})
                while state.status == GameStatus.RUNNING:
                    step(state, {})
                self.assertEqual(evaluate_bases(state), {
                    "A": BaseMetrics("A", busy_time, busy_time / deadline),
                    "B": BaseMetrics("B", 0, 0.0),
                    "F": BaseMetrics("F", 0, 0.0),
                })

    def test_report_with_no_completions_has_absent_finish_statistics(self) -> None:
        state = create_initial_state(replace(deterministic_v1(), deadline=2))
        while state.status == GameStatus.RUNNING:
            step(state, {patrol_id: Wait() for patrol_id in ready_patrol_ids(state)})
        report = evaluate_game(state)
        self.assertEqual(report.status, GameStatus.TIMED_OUT)
        self.assertEqual(report.ended_at, 2)
        self.assertEqual(report.completed_patrols, 0)
        self.assertEqual(report.completion_fraction, 0.0)
        self.assertIsNone(report.mean_finish_time)
        self.assertIsNone(report.last_finish_time)
        self.assertIsNone(report.finish_time_gap)
        self.assertEqual(report.total_queue_wait_time, 0)
        self.assertEqual(report.mean_queue_wait_time, 0.0)
        self.assertTrue(all(base.busy_time == 0 and base.utilization == 0.0
                            for base in report.bases))
        self.assertTrue(all(patrol.voluntary_wait_time == 2 and patrol.finish_time is None
                            for patrol in report.patrols))

    def test_single_completed_patrol_has_zero_finish_gap(self) -> None:
        state = create_initial_state(replace(deterministic_v1(), patrol_ids=("P1",)))
        destinations = iter(("A", "S", "B", "S", "F"))
        while state.status == GameStatus.RUNNING:
            decisions = {"P1": Move(next(destinations))} if ready_patrol_ids(state) else {}
            step(state, decisions)
        report = evaluate_game(state)
        self.assertEqual(report.total_patrols, 1)
        self.assertEqual(report.completed_patrols, 1)
        self.assertEqual(report.completion_fraction, 1.0)
        self.assertEqual(report.mean_finish_time, 12.0)
        self.assertEqual(report.last_finish_time, 12)
        self.assertEqual(report.finish_time_gap, 0)

    def test_timeout_clips_travel_queue_service_and_keeps_wait_separate(self) -> None:
        config = replace(deterministic_v1(), deadline=3, edges=(
            Edge("S", "A", 5), Edge("S", "B", 1), Edge("S", "F", 1),
        ))
        state = create_initial_state(config)
        step(state, {"P1": Move("A"), "P2": Move("B"),
                     "P3": Wait(), "P4": Move("B")})
        step(state, {"P3": Wait()})
        step(state, {"P3": Wait()})
        metrics = evaluate_patrols(state)
        self.assertEqual(metrics, {
            "P1": PatrolMetrics("P1", 3, 0, 0, 0, None),
            "P2": PatrolMetrics("P2", 1, 0, 2, 0, None),
            "P3": PatrolMetrics("P3", 0, 0, 0, 3, None),
            "P4": PatrolMetrics("P4", 1, 2, 0, 0, None),
        })
        for result in metrics.values():
            self.assert_total_time(result, 3)

    def test_arrival_or_service_end_at_deadline_adds_no_extra_minute(self) -> None:
        for deadline in (1, 3):
            with self.subTest(deadline=deadline):
                state = create_initial_state(replace(deterministic_v1(), deadline=deadline))
                step(state, {patrol_id: Move("A") for patrol_id in state.patrols})
                while state.status == GameStatus.RUNNING:
                    step(state, {})
                metrics = evaluate_patrols(state)
                self.assertEqual(metrics["P1"], PatrolMetrics(
                    "P1", 1, 0, deadline - 1, 0, None,
                ))
                for patrol_id in ("P2", "P3", "P4"):
                    self.assertEqual(metrics[patrol_id], PatrolMetrics(
                        patrol_id, 1, deadline - 1, 0, 0, None,
                    ))

    def test_wait_at_completed_base_does_not_count_as_queue_or_service(self) -> None:
        config = replace(deterministic_v1(), deadline=5, patrol_ids=("P1", "P2"))
        state = create_initial_state(config)
        step(state, {"P1": Move("A"), "P2": Move("A")})
        step(state, {})
        step(state, {})
        step(state, {"P1": Wait()})
        step(state, {"P1": Wait()})
        self.assertEqual(evaluate_patrols(state), {
            "P1": PatrolMetrics("P1", 1, 0, 2, 2, None),
            "P2": PatrolMetrics("P2", 1, 2, 2, 0, None),
        })

    def test_running_games_are_rejected_without_modifying_state(self) -> None:
        state = create_initial_state(deterministic_v1())
        for minute in (0, 1):
            with self.subTest(minute=minute):
                before = deepcopy(state)
                for evaluate in (evaluate_patrols, evaluate_bases, evaluate_game):
                    with self.assertRaises(ValueError):
                        evaluate(state)
                self.assertEqual(state, before)
                if minute == 0:
                    step(state, {patrol_id: Wait() for patrol_id in state.patrols})


if __name__ == "__main__":
    unittest.main()
