"""Test generati con AI per simulazione di una scelta e ricompensa.

Verificano esempi manuali, copia indipendente, modello delle altre pattuglie,
confini temporali e riproducibilità delle decisioni casuali.
"""

from dataclasses import replace
import unittest

from scout_ai.decisions import choose_greedy_base
from scout_ai.domain import BaseConfig, EventKind
from scout_ai.rollouts import completion_reward, simulate_rollout
from scout_ai.runner import advance_run, clone_run, create_run
from scout_ai.scenarios import grid_v1


class RolloutTests(unittest.TestCase):
    def test_first_choice_changes_outcome_without_modifying_source(self):
        source = create_run(grid_v1())
        before = clone_run(source)
        for base, finish in (("A", 15), ("B", 17)):
            result = simulate_rollout(source, "P1", base, seed=0)
            self.assertEqual(result.finish_time, finish)
            self.assertEqual(result.end_time, finish)
            self.assertEqual(result.simulated_steps, finish)
            self.assertAlmostEqual(result.reward, (21 - finish) / 21)
            entries = [e for e in result.events if e.kind == EventKind.QUEUE_ENTERED]
            first_entries = {e.patrol_id: e.base_id for e in entries if e.time == 2}
            self.assertEqual(first_entries, {"P1": base, "P2": "A", "P3": "A", "P4": "A"})
            self.assertFalse(any(e.kind == EventKind.GAME_TIMED_OUT for e in result.events))
        self.assertEqual(source, before)

    def test_midgame_start_preserves_other_commitments_and_prior_history(self):
        source = create_run(grid_v1())
        source.targets["P2"] = next(b for b in source.game.config.bases if b.base_id == "B")
        result = simulate_rollout(source, "P1", "A")
        self.assertTrue(any(e.kind == EventKind.QUEUE_ENTERED and e.patrol_id == "P2"
                            and e.base_id == "B" and e.time == 2 for e in result.events))
        source = create_run(grid_v1())
        for _ in range(4):
            advance_run(source, choose_greedy_base)
        before = clone_run(source)
        result = simulate_rollout(source, "P1", "B")
        self.assertEqual(result.start_time, 4)
        self.assertEqual(result.finish_time, 15)
        self.assertEqual(result.simulated_steps, 11)
        self.assertAlmostEqual(result.reward, 6 / 17)
        self.assertTrue(all(e.time >= 4 for e in result.events))
        self.assertEqual(result.events[0].kind, EventKind.MOVE_STARTED)
        self.assertEqual(source, before)

    def test_timeout_and_completion_exactly_at_deadline(self):
        for deadline in (14, 15):
            result = simulate_rollout(create_run(replace(grid_v1(), deadline=deadline)), "P1", "A")
            self.assertEqual(result.end_time, deadline)
            if deadline == 14:
                self.assertIsNone(result.finish_time)
                self.assertEqual(result.reward, 0)
            else:
                self.assertEqual(result.finish_time, 15)
                self.assertAlmostEqual(result.reward, 1 / 16)

    def test_reward_prefers_earlier_success_and_validates_bounds(self):
        self.assertGreater(completion_reward(4, 20, 10), completion_reward(4, 20, 15))
        self.assertGreater(completion_reward(4, 20, 20), completion_reward(4, 20, None))
        for start, deadline, finish in ((20, 20, None), (-1, 20, 10), (4, 20, 3), (4, 20, 21)):
            with self.assertRaises(ValueError):
                completion_reward(start, deadline, finish)

    def test_invalid_first_decisions_leave_source_unchanged(self):
        for pid, base in (("unknown", "A"), ("P1", "unknown"), ("P1", "F")):
            source = create_run(grid_v1())
            before = clone_run(source)
            with self.assertRaises(ValueError):
                simulate_rollout(source, pid, base)
            self.assertEqual(source, before)
        for minute in (1, 3, 20):
            source = create_run(grid_v1())
            for _ in range(minute):
                advance_run(source, choose_greedy_base)
            before = clone_run(source)
            with self.assertRaises(ValueError):
                simulate_rollout(source, "P1", "B")
            self.assertEqual(source, before)

    def test_random_followup_is_reproducible_with_a_real_branching_choice(self):
        config = grid_v1()
        # After A, both B and an optional C are candidates for P1.
        config = replace(config, bases=(*config.bases, BaseConfig("C", "N4", 1, 1)), deadline=30)
        source = create_run(config)
        first = simulate_rollout(source, "P1", "A", seed=0)
        other = simulate_rollout(source, "P1", "A", seed=1)
        replay = simulate_rollout(source, "P1", "A", seed=0)
        self.assertEqual(first, replay)
        routes = lambda result: [e.base_id for e in result.events
                                 if e.patrol_id == "P1" and e.kind == EventKind.QUEUE_ENTERED]
        self.assertNotEqual(routes(first), routes(other))
        self.assertEqual(source.game.time, 0)
        self.assertEqual(source.game.events, [])
