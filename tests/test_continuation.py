"""Test generati con AI per copie indipendenti e prosecuzione da metà partita.

Confrontano cronologie complete, mete conservate, risorse e rami alternativi.
"""

from dataclasses import replace
import unittest

from scout_ai.decisions import choose_greedy_base, choose_queue_aware_base, make_random_selector
from scout_ai.domain import Travel
from scout_ai.evaluation import evaluate_game
from scout_ai.runner import advance_run, clone_run, continue_run, create_run, run_game
from scout_ai.scenarios import grid_v1


class ContinuationTests(unittest.TestCase):
    def test_resume_matches_uninterrupted_history_at_several_boundaries(self):
        for selector, reconsider in ((choose_greedy_base, None),
                                     (choose_queue_aware_base, choose_queue_aware_base)):
            config = grid_v1()
            expected = run_game(config, selector, reconsider=reconsider)
            for minute in (1, 3, 5, 10, 20):
                with self.subTest(selector=selector.__name__, minute=minute):
                    original = create_run(config)
                    for _ in range(minute):
                        advance_run(original, selector, reconsider=reconsider)
                    before = clone_run(original)
                    branch = clone_run(original)
                    result = continue_run(branch, selector, reconsider=reconsider)
                    self.assertEqual(original, before)
                    self.assertEqual(result.events, expected.events)
                    self.assertEqual(evaluate_game(result), evaluate_game(expected))

    def test_journey_and_committed_destination_survive_clone(self):
        config = grid_v1()
        config = replace(config, edges=tuple(replace(e, travel_time=3)
                         if (e.origin, e.destination) == ("N0", "N3") else e for e in config.edges))
        a = next(b for b in config.bases if b.base_id == "A")
        original = create_run(config)
        advance_run(original, lambda state, pid: a)
        self.assertIsInstance(original.game.patrols["P1"].location, Travel)
        branch = clone_run(original)

        def unexpected_choice(state, pid):
            self.fail("An existing destination must be retained until entry.")

        for _ in range(4):
            advance_run(branch, unexpected_choice)
        self.assertEqual(branch.game.bases["A"].occupant, "P1")
        self.assertEqual(branch.game.bases["A"].queue, ["P2", "P3", "P4"])
        self.assertEqual(original.game.time, 1)
        self.assertEqual(original.targets["P1"], a)

    def test_mutable_state_and_history_are_independent(self):
        original = create_run(grid_v1())
        for _ in range(5):
            advance_run(original, choose_greedy_base)
        before = clone_run(original)
        branch = clone_run(original)
        branch.game.patrols["P1"].inventory.clear()
        branch.game.patrols["P1"].completed_bases.clear()
        branch.game.bases["A"].queue.clear()
        branch.game.events.clear()
        branch.targets.clear()
        self.assertEqual(original, before)

    def test_branches_can_use_different_future_choices(self):
        original = create_run(grid_v1())
        before = clone_run(original)
        greedy_branch = clone_run(original)
        waiting_branch = clone_run(original)
        greedy = continue_run(greedy_branch, choose_greedy_base)
        waiting = continue_run(waiting_branch, lambda state, pid: None)
        self.assertEqual(evaluate_game(greedy).completed_patrols, 2)
        self.assertEqual(evaluate_game(waiting).completed_patrols, 0)
        self.assertEqual(original, before)

    def test_random_branches_use_separate_reproducible_selectors(self):
        original = create_run(grid_v1())
        advance_run(original, choose_greedy_base)
        first = continue_run(clone_run(original), make_random_selector(7))
        continue_run(clone_run(original), make_random_selector(9))
        replay = continue_run(clone_run(original), make_random_selector(7))
        self.assertEqual(first.events, replay.events)
        self.assertEqual(original.game.time, 1)

    def test_failed_turn_preserves_targets_and_closed_run_cannot_advance(self):
        run = create_run(grid_v1())
        before = clone_run(run)
        a = next(b for b in run.game.config.bases if b.base_id == "A")

        def invalid_last_choice(state, pid):
            return replace(a, node_id="missing") if pid == "P4" else a

        with self.assertRaises(ValueError):
            advance_run(run, invalid_last_choice)
        self.assertEqual(run, before)
        continue_run(run, choose_greedy_base)
        closed = clone_run(run)
        self.assertEqual(continue_run(run, choose_greedy_base), closed.game)
        with self.assertRaises(ValueError):
            advance_run(run, choose_greedy_base)
        self.assertEqual(run, closed)
