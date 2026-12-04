"""Test generati con AI per verificare quando una pattuglia sceglie la base."""

from dataclasses import replace
import unittest

from scout_ai.domain import EventKind
from scout_ai.runner import run_game
from scout_ai.scenarios import grid_v1


class RunnerTests(unittest.TestCase):
    def test_target_is_kept_until_entry_and_selected_again_after_service(self):
        config = replace(grid_v1(), patrol_ids=("P1",), deadline=5)
        base_a = next(base for base in config.bases if base.base_id == "A")
        calls = []

        def select(state, patrol_id):
            calls.append((state.time, state.patrols[patrol_id].location))
            return base_a if state.time == 0 else None

        state = run_game(config, select)
        self.assertEqual(calls, [(0, "N0"), (4, "N6")])
        self.assertEqual([(e.time, e.destination) for e in state.events
                          if e.kind == EventKind.ARRIVED], [(1, "N3"), (2, "N6")])
        self.assertEqual([(e.time, e.base_id) for e in state.events
                          if e.kind == EventKind.SERVICE_STARTED], [(2, "A")])

    def test_no_target_waits_one_minute_then_retries(self):
        config = replace(grid_v1(), patrol_ids=("P1",), deadline=2)
        base_a = next(base for base in config.bases if base.base_id == "A")

        def select(state, patrol_id):
            return None if state.time == 0 else base_a

        state = run_game(config, select)
        self.assertEqual([e.time for e in state.events if e.kind == EventKind.WAIT_STARTED], [0])
        self.assertEqual([(e.time, e.destination) for e in state.events
                          if e.kind == EventKind.MOVE_STARTED], [(1, "N3")])
