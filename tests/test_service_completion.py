"""Test generati con AI a supporto della verifica dei completamenti delle prove.

Controllano effetti al termine, eventi simultanei e traccia prescritta in SPEC.md.
La traccia usa partenze fissate e verifica anche chiusura e timeout a scadenze
diverse, confrontando primitive e turni completi. Non verifica politiche.
"""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.domain import (
    EventKind, GameEvent, GameStatus, Move, PatrolMode, create_initial_state,
)
from scout_ai.evaluation import BaseMetrics, PatrolMetrics, evaluate_game, evaluate_patrols
from scout_ai.scenarios import deterministic_v1
from scout_ai.simulator import advance_time, start_move, start_services, step


class ServiceCompletionTests(unittest.TestCase):
    def test_rewards_and_free_capacity_appear_only_at_exact_completion(self) -> None:
        for base_id, item, end_time in (("A", "token", 3), ("B", "map", 4)):
            with self.subTest(base=base_id):
                state = create_initial_state(deterministic_v1())
                start_move(state, "P1", Move(base_id))
                advance_time(state)
                start_services(state)
                patrol = state.patrols["P1"]
                while state.time < end_time - 1:
                    advance_time(state)
                    self.assertEqual(patrol.mode, PatrolMode.SERVING)
                    self.assertFalse(patrol.inventory)
                    self.assertFalse(patrol.completed_bases)
                    self.assertEqual(state.bases[base_id].occupant, "P1")
                advance_time(state)
                self.assertEqual(state.time, end_time)
                self.assertEqual(patrol.mode, PatrolMode.IDLE)
                self.assertEqual(patrol.location, base_id)
                self.assertEqual(patrol.inventory, {item})
                self.assertEqual(patrol.completed_bases, {base_id})
                self.assertEqual(patrol.next_decision_time, end_time)
                self.assertIsNone(patrol.service_end_time)
                self.assertIsNone(patrol.queue_arrival_time)
                self.assertIsNone(patrol.finish_time)
                self.assertIsNone(state.bases[base_id].occupant)
                start_move(state, "P1", Move("S"))

    def test_completion_and_new_arrival_preserve_preexisting_queue(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P4", Move("B"))
        advance_time(state)
        start_services(state)
        start_move(state, "P3", Move("B"))
        advance_time(state)
        advance_time(state)
        start_move(state, "P1", Move("B"))
        advance_time(state)
        self.assertEqual(state.time, 4)
        self.assertIsNone(state.bases["B"].occupant)
        self.assertEqual(state.patrols["P4"].inventory, {"map"})
        self.assertEqual(state.bases["B"].queue, ["P3", "P1"])
        start_move(state, "P4", Move("S"))
        start_services(state)
        self.assertEqual(state.bases["B"].occupant, "P3")
        self.assertEqual(state.bases["B"].queue, ["P1"])
        self.assertEqual(state.patrols["P3"].service_end_time, 7)

    def test_simultaneous_completions_release_both_bases(self) -> None:
        state = create_initial_state(deterministic_v1())
        start_move(state, "P1", Move("B"))
        advance_time(state)
        start_services(state)
        start_move(state, "P2", Move("A"))
        advance_time(state)
        start_services(state)
        advance_time(state)
        advance_time(state)
        self.assertEqual(state.time, 4)
        self.assertEqual(state.patrols["P1"].inventory, {"map"})
        self.assertEqual(state.patrols["P2"].inventory, {"token"})
        for base_id, patrol_id in (("B", "P1"), ("A", "P2")):
            self.assertIsNone(state.bases[base_id].occupant)
            self.assertEqual(state.patrols[patrol_id].mode, PatrolMode.IDLE)
            self.assertEqual(state.patrols[patrol_id].completed_bases, {base_id})

    def test_final_completion_records_finish_time_and_prevents_more_moves(self) -> None:
        state = create_initial_state(deterministic_v1())
        patrol = state.patrols["P1"]
        patrol.completed_bases = {"A", "B"}
        patrol.inventory = {"token", "map"}
        start_move(state, "P1", Move("F"))
        advance_time(state)
        start_services(state)
        advance_time(state)
        self.assertEqual(patrol.mode, PatrolMode.SERVING)
        self.assertIsNone(patrol.finish_time)
        advance_time(state)
        self.assertEqual(patrol.mode, PatrolMode.COMPLETED)
        self.assertEqual(patrol.finish_time, 3)
        self.assertEqual(patrol.location, "F")
        self.assertEqual(patrol.inventory, {"map"})
        self.assertEqual(patrol.completed_bases, {"A", "B", "F"})
        self.assertIsNone(state.bases["F"].occupant)
        self.assertIsNone(patrol.service_end_time)
        before = deepcopy(state)
        with self.assertRaises(ValueError):
            start_move(state, "P1", Move("S"))
        self.assertEqual(state, before)
        finished_patrol = deepcopy(patrol)
        advance_time(state)
        start_services(state)
        self.assertEqual(patrol, finished_patrol)

    def test_only_services_ending_by_deadline_complete(self) -> None:
        for departure_time, completes in ((17, True), (18, False)):
            with self.subTest(departure_time=departure_time):
                state = create_initial_state(deterministic_v1())
                state.time = departure_time
                patrol = state.patrols["P1"]
                patrol.completed_bases = {"A", "B"}
                patrol.inventory = {"token", "map"}
                start_move(state, "P1", Move("F"))
                advance_time(state)
                start_services(state)
                while state.time < 20:
                    advance_time(state)
                self.assertEqual(patrol.inventory, {"map"})
                if completes:
                    self.assertEqual(patrol.mode, PatrolMode.COMPLETED)
                    self.assertEqual(patrol.finish_time, 20)
                    self.assertIn("F", patrol.completed_bases)
                    self.assertIsNone(state.bases["F"].occupant)
                else:
                    self.assertEqual(patrol.mode, PatrolMode.TIMED_OUT)
                    self.assertEqual(patrol.mode_before_timeout, PatrolMode.SERVING)
                    self.assertIsNone(patrol.finish_time)
                    self.assertNotIn("F", patrol.completed_bases)
                    self.assertEqual(state.bases["F"].occupant, "P1")
                    self.assertEqual(patrol.service_end_time, 21)

    def run_prescribed_trace(self, deadline: int, use_step: bool = False):
        state = create_initial_state(replace(deterministic_v1(), deadline=deadline))
        departures = {
            0: (("P1", "A"), ("P2", "A"), ("P3", "B"), ("P4", "B")),
            3: (("P1", "S"),),
            4: (("P1", "B"), ("P3", "S")),
            5: (("P2", "S"), ("P3", "A")),
            6: (("P2", "B"),),
            7: (("P4", "S"),),
            8: (("P3", "S"), ("P4", "A")),
            9: (("P3", "F"),),
            10: (("P1", "S"),),
            11: (("P1", "F"), ("P4", "S")),
            12: (("P4", "F"),),
            13: (("P2", "S"),),
            14: (("P2", "F"),),
        }
        services = {base_id: [] for base_id in state.bases}
        waits = {patrol_id: 0 for patrol_id in state.patrols}
        while True:
            time = state.time
            previous = {base_id: base.occupant for base_id, base in state.bases.items()}
            if use_step:
                step(state, {patrol_id: Move(destination)
                             for patrol_id, destination in departures.get(time, ())})
            else:
                for patrol_id, destination in departures.get(time, ()):
                    start_move(state, patrol_id, Move(destination))
                start_services(state)
            for base_id, base in state.bases.items():
                if previous[base_id] is None and base.occupant is not None:
                    patrol = state.patrols[base.occupant]
                    services[base_id].append((patrol.patrol_id, time, patrol.service_end_time))
                    waits[patrol.patrol_id] += time - patrol.queue_arrival_time

            queued = [patrol_id for base in state.bases.values() for patrol_id in base.queue]
            serving = [base.occupant for base in state.bases.values() if base.occupant]
            self.assertEqual(len(queued), len(set(queued)))
            self.assertEqual(len(serving), len(set(serving)))
            self.assertTrue(set(queued).isdisjoint(serving))
            for patrol_id, patrol in state.patrols.items():
                mode = patrol.mode_before_timeout if patrol.mode == PatrolMode.TIMED_OUT else patrol.mode
                self.assertEqual(mode == PatrolMode.QUEUED, patrol_id in queued)
                self.assertEqual(mode == PatrolMode.SERVING, patrol_id in serving)
                spent_token = "F" in patrol.completed_bases or (
                    mode == PatrolMode.SERVING and patrol.location == "F"
                )
                self.assertEqual(int("A" in patrol.completed_bases),
                                 int("token" in patrol.inventory) + int(spent_token))
                self.assertEqual("map" in patrol.inventory, "B" in patrol.completed_bases)

            if state.status != GameStatus.RUNNING:
                break
            if not use_step:
                advance_time(state)
        return state, services, waits

    def test_complete_turns_match_primitives_for_all_prescribed_deadlines(self) -> None:
        for deadline in (20, 18, 17):
            with self.subTest(deadline=deadline):
                primitive_result = self.run_prescribed_trace(deadline=deadline)
                turn_result = self.run_prescribed_trace(deadline=deadline, use_step=True)
                self.assertEqual(turn_result, primitive_result)

    def test_prescribed_trace_matches_manual_services_waits_and_finishes(self) -> None:
        state, services, waits = self.run_prescribed_trace(deadline=20)
        self.assertEqual(state.status, GameStatus.COMPLETED)
        self.assertEqual(state.ended_at, 18)
        self.assertEqual(state.time, 18)
        self.assertEqual(services, {
            "A": [("P1", 1, 3), ("P2", 3, 5), ("P3", 6, 8), ("P4", 9, 11)],
            "B": [("P3", 1, 4), ("P4", 4, 7), ("P1", 7, 10), ("P2", 10, 13)],
            "F": [("P3", 10, 12), ("P1", 12, 14), ("P4", 14, 16), ("P2", 16, 18)],
        })
        self.assertEqual(waits, {"P1": 2, "P2": 6, "P3": 0, "P4": 4})
        self.assertEqual({key: patrol.finish_time for key, patrol in state.patrols.items()},
                         {"P1": 14, "P2": 18, "P3": 12, "P4": 16})
        for patrol in state.patrols.values():
            self.assertEqual(patrol.mode, PatrolMode.COMPLETED)
            self.assertEqual(patrol.inventory, {"map"})
            self.assertEqual(patrol.completed_bases, {"A", "B", "F"})
        self.assertTrue(all(base.occupant is None and not base.queue
                            for base in state.bases.values()))

    def test_prescribed_trace_completes_exactly_at_deadline_18(self) -> None:
        state, _, _ = self.run_prescribed_trace(deadline=18)
        self.assertEqual(state.status, GameStatus.COMPLETED)
        self.assertEqual(state.ended_at, 18)
        self.assertTrue(all(patrol.mode == PatrolMode.COMPLETED
                            and patrol.mode_before_timeout is None
                            for patrol in state.patrols.values()))
        self.assertEqual(evaluate_patrols(state)["P2"],
                         PatrolMetrics("P2", 5, 6, 7, 0, 18))

    def test_event_history_reconstructs_manual_services_waits_and_finishes(self) -> None:
        expected_services = {
            "A": [("P1", 1, 3), ("P2", 3, 5), ("P3", 6, 8), ("P4", 9, 11)],
            "B": [("P3", 1, 4), ("P4", 4, 7), ("P1", 7, 10), ("P2", 10, 13)],
            "F": [("P3", 10, 12), ("P1", 12, 14), ("P4", 14, 16), ("P2", 16, 18)],
        }
        for deadline in (20, 18):
            with self.subTest(deadline=deadline):
                state, _, _ = self.run_prescribed_trace(deadline, use_step=True)
                arrivals = {}
                starts = {}
                services = {base_id: [] for base_id in state.bases}
                waits = {patrol_id: 0 for patrol_id in state.patrols}
                finishes = {}
                for event in state.events:
                    key = (event.patrol_id, event.base_id)
                    if event.kind == EventKind.QUEUE_ENTERED:
                        self.assertNotIn(key, arrivals)
                        arrivals[key] = event.time
                    elif event.kind == EventKind.SERVICE_STARTED:
                        self.assertNotIn(key, starts)
                        starts[key] = event.time
                        waits[event.patrol_id] += event.time - arrivals[key]
                    elif event.kind == EventKind.SERVICE_COMPLETED:
                        services[event.base_id].append(
                            (event.patrol_id, starts.pop(key), event.time)
                        )
                    elif event.kind == EventKind.PATROL_COMPLETED:
                        self.assertNotIn(event.patrol_id, finishes)
                        finishes[event.patrol_id] = event.time
                self.assertEqual(services, expected_services)
                self.assertEqual(waits, {"P1": 2, "P2": 6, "P3": 0, "P4": 4})
                self.assertEqual(finishes, {"P1": 14, "P2": 18, "P3": 12, "P4": 16})
                self.assertEqual(starts, {})
                self.assertEqual(len(arrivals), 12)
                self.assertEqual(sum(event.kind == EventKind.MOVE_STARTED
                                     for event in state.events), 20)
                self.assertEqual(sum(event.kind == EventKind.ARRIVED
                                     for event in state.events), 20)
                self.assertEqual([event.time for event in state.events],
                                 sorted(event.time for event in state.events))
                self.assertEqual(state.events[-3:], [
                    GameEvent(18, EventKind.SERVICE_COMPLETED, "P2", base_id="F"),
                    GameEvent(18, EventKind.PATROL_COMPLETED, "P2", base_id="F"),
                    GameEvent(18, EventKind.GAME_COMPLETED),
                ])
                self.assertEqual(sum(event.kind == EventKind.GAME_COMPLETED
                                     for event in state.events), 1)
                self.assertFalse(any(event.kind in (
                    EventKind.WAIT_STARTED, EventKind.PATROL_TIMED_OUT,
                    EventKind.GAME_TIMED_OUT,
                ) for event in state.events))

    def test_event_history_at_17_does_not_record_future_final_completion(self) -> None:
        state, _, _ = self.run_prescribed_trace(17, use_step=True)
        self.assertEqual(state.events[-2:], [
            GameEvent(17, EventKind.PATROL_TIMED_OUT, "P2"),
            GameEvent(17, EventKind.GAME_TIMED_OUT),
        ])
        self.assertTrue(all(event.time <= 17 for event in state.events))
        self.assertFalse(any(event.patrol_id == "P2" and (
            event.kind == EventKind.PATROL_COMPLETED or
            (event.kind == EventKind.SERVICE_COMPLETED and event.base_id == "F")
        ) for event in state.events))
        self.assertEqual(sum(event.kind == EventKind.SERVICE_COMPLETED
                             for event in state.events), 11)

    def test_prescribed_trace_times_out_at_17_without_refunding_token(self) -> None:
        state, _, waits = self.run_prescribed_trace(deadline=17)
        self.assertEqual(state.time, 17)
        self.assertEqual(state.status, GameStatus.TIMED_OUT)
        self.assertEqual(state.ended_at, 17)
        self.assertEqual({key: patrol.finish_time for key, patrol in state.patrols.items()},
                         {"P1": 14, "P2": None, "P3": 12, "P4": 16})
        patrol = state.patrols["P2"]
        self.assertEqual(patrol.mode, PatrolMode.TIMED_OUT)
        self.assertEqual(patrol.mode_before_timeout, PatrolMode.SERVING)
        self.assertEqual(patrol.location, "F")
        self.assertEqual(patrol.service_end_time, 18)
        self.assertEqual(patrol.completed_bases, {"A", "B"})
        self.assertEqual(patrol.inventory, {"map"})
        self.assertEqual(state.bases["F"].occupant, "P2")
        self.assertEqual(waits, {"P1": 2, "P2": 6, "P3": 0, "P4": 4})
        self.assertEqual(evaluate_patrols(state), {
            "P1": PatrolMetrics("P1", 5, 2, 7, 0, 14),
            "P2": PatrolMetrics("P2", 5, 6, 6, 0, None),
            "P3": PatrolMetrics("P3", 5, 0, 7, 0, 12),
            "P4": PatrolMetrics("P4", 5, 4, 7, 0, 16),
        })
        report = evaluate_game(state)
        self.assertEqual(report.total_patrols, 4)
        self.assertEqual(report.completed_patrols, 3)
        self.assertEqual(report.completion_fraction, 0.75)
        self.assertEqual(report.mean_finish_time, 14.0)
        self.assertIsNone(report.last_finish_time)
        self.assertIsNone(report.finish_time_gap)
        self.assertEqual(report.total_queue_wait_time, 12)
        self.assertEqual(report.mean_queue_wait_time, 3.0)
        self.assertEqual(report.bases, (
            BaseMetrics("A", 8, 8 / 17),
            BaseMetrics("B", 12, 12 / 17),
            BaseMetrics("F", 7, 7 / 17),
        ))
        self.assertEqual(sum(base.busy_time for base in report.bases),
                         sum(patrol.service_time for patrol in report.patrols))
        for patrol_id in ("P1", "P3", "P4"):
            self.assertEqual(state.patrols[patrol_id].mode, PatrolMode.COMPLETED)
            self.assertIsNone(state.patrols[patrol_id].mode_before_timeout)


if __name__ == "__main__":
    unittest.main()
