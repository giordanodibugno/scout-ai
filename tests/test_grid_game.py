"""Test generati con AI per la traccia completa e l'integrazione di A*.

Le azioni del riferimento sono prescritte da SPEC_GRID.md. La demo usa A*
per i percorsi mantenendo gli stessi ordini di basi. Si confrontano servizi,
risorse, timeout e resoconti, senza affermare ottimalita delle strategie.
"""

from dataclasses import replace
import unittest

from scout_ai.demo import run_astar_game
from scout_ai.domain import EnterBase, EventKind, GameStatus, Move, PatrolMode, create_initial_state
from scout_ai.evaluation import BaseMetrics, PatrolMetrics, evaluate_game
from scout_ai.scenarios import grid_v1
from scout_ai.simulator import ready_patrol_ids, step


class GridGameTests(unittest.TestCase):
    def run_manual_trace(self, deadline):
        state = create_initial_state(replace(grid_v1(), deadline=deadline))
        first = (Move("N3"), Move("N6"), EnterBase("A"), Move("N3"), Move("N0"),
                 Move("N1"), Move("N2"), EnterBase("B"), Move("N5"), Move("N8"), EnterBase("F"))
        second = (Move("N1"), Move("N2"), EnterBase("B"), Move("N1"), Move("N0"),
                  Move("N3"), Move("N6"), EnterBase("A"), Move("N7"), Move("N8"), EnterBase("F"))
        actions = {patrol_id: iter(first if patrol_id in ("P1", "P2") else second)
                   for patrol_id in state.config.patrol_ids}
        while state.status == GameStatus.RUNNING:
            step(state, {patrol_id: next(actions[patrol_id]) for patrol_id in ready_patrol_ids(state)})
            queued = [p for base in state.bases.values() for p in base.queue]
            serving = [base.occupant for base in state.bases.values() if base.occupant]
            self.assertEqual(len(queued), len(set(queued)))
            self.assertEqual(len(serving), len(set(serving)))
            self.assertTrue(set(queued).isdisjoint(serving))
            for patrol_id, patrol in state.patrols.items():
                mode = patrol.mode_before_timeout if patrol.mode == PatrolMode.TIMED_OUT else patrol.mode
                self.assertEqual(mode == PatrolMode.QUEUED, patrol_id in queued)
                self.assertEqual(mode == PatrolMode.SERVING, patrol_id in serving)
                spent_token = "F" in patrol.completed_bases or (
                    mode == PatrolMode.SERVING and patrol.location == "N8"
                )
                self.assertEqual(int("A" in patrol.completed_bases),
                                 int("token" in patrol.inventory) + int(spent_token))
                self.assertEqual("map" in patrol.inventory, "B" in patrol.completed_bases)
        return state

    def test_manual_grid_trace_matches_specified_services_metrics_and_timeout(self) -> None:
        state = self.run_manual_trace(20)
        report = evaluate_game(state)
        self.assertEqual(report.status, GameStatus.TIMED_OUT)
        self.assertEqual(report.ended_at, 20)
        self.assertEqual(report.patrols, (
            PatrolMetrics("P1", 8, 0, 7, 0, 15), PatrolMetrics("P2", 8, 4, 7, 0, 19),
            PatrolMetrics("P3", 10, 0, 7, 0, 17), PatrolMetrics("P4", 10, 4, 6, 0, None),
        ))
        self.assertEqual(report.bases, (BaseMetrics("A", 8, .4), BaseMetrics("B", 12, .6),
                                       BaseMetrics("F", 7, .35)))
        self.assertEqual(report.completed_patrols, 3)
        self.assertEqual(report.mean_finish_time, 17)
        self.assertEqual(report.total_queue_wait_time, 8)
        self.assertEqual(report.mean_queue_wait_time, 2)
        self.assertIsNone(report.last_finish_time)
        self.assertIsNone(report.finish_time_gap)
        expected_starts = {
            "A": [("P1", 2), ("P2", 4), ("P3", 9), ("P4", 12)],
            "B": [("P3", 2), ("P4", 5), ("P1", 8), ("P2", 11)],
            "F": [("P1", 13), ("P3", 15), ("P2", 17), ("P4", 19)],
        }
        for base_id, expected in expected_starts.items():
            self.assertEqual([(event.patrol_id, event.time) for event in state.events
                              if event.kind == EventKind.SERVICE_STARTED and event.base_id == base_id],
                             expected)
        self.assertEqual(state.patrols["P4"].inventory, {"map"})
        self.assertEqual(state.patrols["P4"].mode_before_timeout, PatrolMode.SERVING)
        self.assertEqual(state.patrols["P4"].service_end_time, 21)

    def test_astar_decisions_match_manual_reference_at_20_and_21(self) -> None:
        for deadline in (20, 21):
            with self.subTest(deadline=deadline):
                reference = self.run_manual_trace(deadline)
                state = run_astar_game(replace(grid_v1(), deadline=deadline))
                report = evaluate_game(state)
                self.assertEqual(report, evaluate_game(reference))
                services = lambda game: [event for event in game.events if event.kind in (
                    EventKind.SERVICE_STARTED, EventKind.SERVICE_COMPLETED,
                )]
                self.assertEqual(services(state), services(reference))
                if deadline == 21:
                    self.assertEqual(report.status, GameStatus.COMPLETED)
                    self.assertEqual(report.completed_patrols, 4)
                    self.assertEqual(report.mean_finish_time, 18)
                    self.assertEqual(report.last_finish_time, 21)
                    self.assertEqual(report.finish_time_gap, 6)
                    self.assertEqual(state.patrols["P4"].finish_time, 21)


if __name__ == "__main__":
    unittest.main()
