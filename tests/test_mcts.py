"""Test generati con AI per confrontare la ricerca con esiti calcolabili a mano."""

from dataclasses import replace
import unittest

from scout_ai.decisions import choose_greedy_base
from scout_ai.domain import BaseConfig
from scout_ai.mcts import run_mcts_game, search_destination
from scout_ai.runner import advance_run, clone_run, create_run
from scout_ai.scenarios import grid_v1


class MCTSTests(unittest.TestCase):
    def test_two_iterations_expand_both_bases_and_count_simulated_minutes(self):
        source = create_run(grid_v1())
        result = search_destination(source, "P1", iterations=2)
        root = result.root
        self.assertEqual(root.visits, 2)
        self.assertEqual(result.simulated_steps, 15 + 17)
        self.assertEqual({base: child.visits for base, child in root.children.items()},
                         {"A": 1, "B": 1})
        self.assertAlmostEqual(root.children["A"].total_reward, 6 / 21)
        self.assertAlmostEqual(root.children["B"].total_reward, 4 / 21)
        self.assertAlmostEqual(root.total_reward, 10 / 21)
        self.assertEqual(result.destination.base_id, "A")
        self.assertEqual(root.run, source)

    def test_uct_explores_both_branches_and_backs_up_the_root_reward_at_every_depth(self):
        source = create_run(grid_v1())
        before = clone_run(source)
        result = search_destination(source, "P1")
        a, b = (result.root.children[k] for k in ("A", "B"))
        self.assertEqual(a.visits + b.visits, 100)
        self.assertGreater(a.visits, b.visits)
        self.assertGreater(b.visits, 2)
        for first, next_base, reward in ((a, "B", 6 / 21), (b, "A", 4 / 21)):
            middle = first.children[next_base]
            final = middle.children["F"]
            self.assertTrue(final.is_terminal)
            self.assertEqual(middle.visits, first.visits - 1)
            self.assertEqual(final.visits, middle.visits - 1)
            for node in (first, middle, final):
                self.assertAlmostEqual(node.total_reward, node.visits * reward)
        self.assertAlmostEqual(result.root.total_reward, a.total_reward + b.total_reward)
        self.assertEqual(source, before)

    def test_midgame_search_uses_current_decision_as_time_origin(self):
        source = create_run(grid_v1())
        for _ in range(4):
            advance_run(source, choose_greedy_base)
        result = search_destination(source, "P1", iterations=5)
        self.assertEqual(result.destination.base_id, "B")
        self.assertAlmostEqual(result.root.total_reward / 5, 6 / 17)
        self.assertEqual(source.game.time, 4)

    def test_forced_wait_timeout_terminal_and_deadline_completion(self):
        config = grid_v1()
        blocked = replace(config, deadline=2, bases=tuple(
            replace(base, required_items=frozenset({"missing"})) for base in config.bases))
        waiting = search_destination(create_run(blocked), "P1", iterations=4)
        self.assertIsNone(waiting.destination)
        self.assertEqual(waiting.root.visits, 4)
        self.assertEqual(waiting.root.total_reward, 0)
        leaf = waiting.root.children[None].children[None]
        self.assertTrue(leaf.is_terminal)
        closed = search_destination(leaf.run, "P1")
        self.assertIsNone(closed.destination)
        self.assertEqual((closed.root.visits, closed.simulated_steps), (0, 0))
        limited = search_destination(create_run(replace(config, deadline=15)), "P1", iterations=2)
        self.assertAlmostEqual(limited.root.children["A"].total_reward, 1 / 16)
        self.assertEqual(limited.root.children["B"].total_reward, 0)

    def test_seed_reproduces_tree_with_optional_base_and_deeper_alternatives(self):
        config = grid_v1()
        source = create_run(replace(config, bases=(*config.bases, BaseConfig("C", "N4", 1, 1)),
                                    deadline=30))

        def signature(node):
            return (node.visits, node.total_reward,
                    [(a, signature(child)) for a, child in node.children.items()])

        first = search_destination(source, "P1", seed=13)
        replay = search_destination(source, "P1", seed=13)
        other = search_destination(source, "P1", seed=14)
        self.assertEqual(set(first.root.children["A"].children), {"B", "C"})
        self.assertEqual(signature(first.root), signature(replay.root))
        self.assertEqual(first.simulated_steps, replay.simulated_steps)
        self.assertNotEqual(signature(first.root), signature(other.root))

    def test_actual_game_searches_from_same_preturn_commitments(self):
        decisions = []
        final = run_mcts_game(grid_v1(), on_decision=decisions.append)
        first = [r for r in decisions if r.root.run.game.time == 0]
        self.assertEqual([r.destination.base_id for r in first], ["A", "B", "B", "B"])
        self.assertTrue(all(r.root.run.targets == {} for r in first))
        # Both simultaneous searches at t=11 see only P3's prior commitment.
        at_eleven = {r.root.patrol_id: {p: b.base_id for p, b in r.root.run.targets.items()}
                     for r in decisions if r.root.run.game.time == 11}
        self.assertEqual(at_eleven, {"P2": {"P3": "A"}, "P4": {"P3": "A"}})
        self.assertEqual([p.finish_time for p in final.patrols.values()], [19, 17, None, None])

    def test_invalid_budgets_and_single_sample(self):
        source = create_run(grid_v1())
        for budget in (0, -1, 1.5, True):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                search_destination(source, "P1", iterations=budget)
        result = search_destination(source, "P1", iterations=1)
        self.assertEqual(list(result.root.children), [result.destination.base_id])
        self.assertEqual(result.root.visits, 1)
