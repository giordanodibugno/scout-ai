"""Test generati con AI per la riproducibilità e i vincoli della scelta casuale."""

import unittest

from scout_ai.decisions import make_random_selector
from scout_ai.domain import create_initial_state
from scout_ai.runner import run_game
from scout_ai.scenarios import grid_v1


class RandomPolicyTests(unittest.TestCase):
    def test_same_seed_replays_a_whole_game(self):
        config = grid_v1()
        first = run_game(config, make_random_selector(0))
        run_game(config, make_random_selector(1))
        replay = run_game(config, make_random_selector(0))
        self.assertEqual(first.events, replay.events)

    def test_draws_only_from_current_candidates(self):
        state = create_initial_state(grid_v1())
        choose = make_random_selector(0)
        choices = {choose(state, "P1").base_id for _ in range(20)}
        self.assertEqual(choices, {"A", "B"})
        patrol = state.patrols["P1"]
        patrol.completed_bases.add("A")
        self.assertEqual(choose(state, "P1").base_id, "B")
        patrol.completed_bases.add("B")
        self.assertIsNone(choose(state, "P1"))
