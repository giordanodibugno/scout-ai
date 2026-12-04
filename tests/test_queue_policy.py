"""Test generati con AI per verificare su esempi manuali le decisioni sulla fila."""

from dataclasses import replace
import unittest

from scout_ai.decisions import choose_queue_aware_base
from scout_ai.domain import EventKind, create_initial_state
from scout_ai.runner import run_game
from scout_ai.scenarios import grid_v1


class QueuePolicyTests(unittest.TestCase):
    def test_positions_in_the_same_queue_can_produce_different_choices(self):
        config = grid_v1()
        # Initial scores tie at 5. All go to A by ID. At t=3 B costs 4+3=7.
        config = replace(config, bases=tuple(replace(b, duration=3) if b.base_id == "A" else b
                                             for b in config.bases), deadline=4)
        state = run_game(config, choose_queue_aware_base, reconsider=choose_queue_aware_base)
        exits = [(e.patrol_id, e.time) for e in state.events if e.kind == EventKind.QUEUE_LEFT]
        self.assertEqual(exits, [("P3", 3), ("P4", 3)])
        # P2: 2+0+3=5. P3: 2+3+3=8. P4: 2+6+3=11.
        self.assertEqual(state.bases["A"].queue, ["P2"])

    def test_elapsed_time_does_not_drive_departure_and_remote_queue_is_unobserved(self):
        config = grid_v1()
        config = replace(config, bases=tuple(replace(b, duration=5) if b.base_id == "A" else b
                                             for b in config.bases))
        state = create_initial_state(config)
        a = next(b for b in config.bases if b.base_id == "A")
        state.patrols["P2"].location = a.node_id  # At A, before entry.
        state.bases["A"].occupant = "P1"
        state.patrols["P1"].service_end_time = 9
        state.bases["B"].queue = ["P3", "P4"]  # Not visible from A.
        state.time = 5  # Stay: 4+5=9 versus 4+3=7.
        self.assertEqual(choose_queue_aware_base(state, "P2", a).base_id, "B")
        state.time = 8  # Stay: 1+5=6, despite four minutes already spent in service.
        self.assertEqual(choose_queue_aware_base(state, "P2", a).base_id, "A")

    def test_equal_completion_times_keep_current_base_even_if_its_id_is_larger(self):
        state = create_initial_state(grid_v1())
        b = next(base for base in state.config.bases if base.base_id == "B")
        state.patrols["P2"].location = b.node_id
        state.bases["B"].queue = ["P1"]  # At B: 3+3=6. Going to A: 4+2=6.
        self.assertEqual(choose_queue_aware_base(state, "P2", b), b)
