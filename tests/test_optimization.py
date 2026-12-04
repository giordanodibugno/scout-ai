"""Test generati con AI per lo spazio delle collocazioni e il riferimento esaustivo."""

from dataclasses import replace
import unittest
from unittest.mock import patch

from scout_ai.domain import NodePosition
from scout_ai.optimization import (
    GRID_V1_CANDIDATE_SITES, enumerate_placements, evaluate_placement, rank_placements,
    placement_energy, search_annealing, search_local, search_random,
)
from scout_ai.scenarios import grid_v1


class PlacementTests(unittest.TestCase):
    def test_energy_preserves_all_grid_ranks_and_priority_bounds(self):
        rows = rank_placements(grid_v1(), GRID_V1_CANDIDATE_SITES)
        for first, second in zip(rows, rows[1:]):
            if first.ranking_key[:3] == second.ranking_key[:3]:
                self.assertEqual(placement_energy(first), placement_energy(second))
            else:
                self.assertLess(placement_energy(first), placement_energy(second))
        # Test the dominance of each priority even at the full grid bounds.
        row = replace(rows[0], capped_finish_total=0, queue_wait_total=80)
        self.assertLess(placement_energy(row),
                        placement_energy(replace(row, capped_finish_total=1, queue_wait_total=0)))
        self.assertLess(placement_energy(replace(row, capped_finish_total=84)),
                        placement_energy(replace(row, completed_patrols=2, queue_wait_total=0)))

    def test_annealing_can_cross_a_worse_layout_and_remembers_the_best(self):
        sites = GRID_V1_CANDIDATE_SITES
        trap = next(c for c in enumerate_placements(grid_v1(), sites)
                    if tuple(b.node_id for b in c.bases) == ("N2", "N8", "N4"))
        result = search_annealing(trap, sites, seed=7)
        self.assertEqual(result, search_annealing(trap, tuple(reversed(sites)), seed=7))
        self.assertEqual([r.ranking_key[:2] for r in result.history[:3]],
                         [(-3, 72), (-2, 75), (-3, 69)])
        self.assertEqual(result.best.ranking_key[:3], (-3, 69, 18))
        self.assertGreater(result.history[-1].ranking_key[:3], result.best.ranking_key[:3])
        self.assertEqual(len(result.evaluated), 10)
        self.assertEqual(len({r.base_nodes for r in result.evaluated}), 10)
        for first, second in zip(result.history, result.history[1:]):
            self.assertEqual(sum(a != b for a, b in zip(first.base_nodes, second.base_nodes)), 1)

    def test_rejected_repeated_proposal_cools_and_is_only_simulated_once(self):
        sites = GRID_V1_CANDIDATE_SITES
        trap = next(c for c in enumerate_placements(grid_v1(), sites)
                    if tuple(b.node_id for b in c.bases) == ("N2", "N8", "N4"))
        with patch("scout_ai.optimization.Random") as random_class, patch(
                "scout_ai.optimization.evaluate_placement", wraps=evaluate_placement) as simulate:
            rng = random_class.return_value
            rng.randrange.return_value = 0
            rng.choice.side_effect = lambda free: free[0]
            rng.random.side_effect = [0.99, 0.10, 0.01]
            result = search_annealing(trap, sites, max_proposals=3)
            self.assertEqual(simulate.call_count, 2)
            self.assertEqual(rng.random.call_count, 3)
        self.assertEqual(result.proposals, 3)
        self.assertEqual(result.history, result.evaluated)
        self.assertGreater(placement_energy(result.history[-1]), placement_energy(result.best))

    def test_annealing_budgets_and_parameters(self):
        config = grid_v1()
        sites = GRID_V1_CANDIDATE_SITES
        result = search_annealing(config, sites, max_evaluations=1)
        self.assertEqual(result.proposals, 0)
        self.assertEqual(result.evaluated, (evaluate_placement(config),))
        for invalid in ({"initial_temperature": 0}, {"initial_temperature": float("nan")},
                        {"initial_temperature": float("inf")}, {"cooling_rate": 1},
                        {"cooling_rate": 0}, {"max_proposals": 0}, {"max_proposals": 1.5},
                        {"max_evaluations": 0}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                search_annealing(config, sites, **invalid)

    def test_random_budget_includes_start_and_replays_the_same_distinct_draws(self):
        config = grid_v1()
        sites = GRID_V1_CANDIDATE_SITES
        sample = search_random(config, sites, seed=7)
        self.assertEqual(len(sample.evaluated), 10)
        self.assertEqual(len({row.base_nodes for row in sample.evaluated}), 10)
        self.assertEqual(sample.evaluated[0], evaluate_placement(config))
        self.assertEqual(search_random(config, sites, seed=7, max_evaluations=1).best,
                         sample.evaluated[0])
        prefix = search_random(config, tuple(reversed(sites)), seed=7, max_evaluations=6)
        self.assertEqual(prefix.evaluated, sample.evaluated[:6])
        self.assertNotEqual(sample.evaluated, search_random(config, sites, seed=8).evaluated)

    def test_random_search_caps_oversized_budget_and_agrees_with_reference(self):
        config = grid_v1()
        sites = GRID_V1_CANDIDATE_SITES
        sample = search_random(config, sites, max_evaluations=100)
        reference = rank_placements(config, sites)
        self.assertEqual(len(sample.evaluated), 24)
        self.assertEqual({row.base_nodes for row in sample.evaluated},
                         {row.base_nodes for row in reference})
        self.assertEqual(sample.best, reference[0])
        with self.assertRaises(ValueError):
            search_random(config, sites, max_evaluations=0)

    def test_local_search_reaches_reference_best_with_six_actual_games(self):
        original = grid_v1()
        result = search_local(original, GRID_V1_CANDIDATE_SITES, max_evaluations=10)
        reference = rank_placements(original, GRID_V1_CANDIDATE_SITES)[0]
        self.assertEqual(result.stop_reason, "local_optimum")
        self.assertEqual(result.evaluations, 6)
        self.assertEqual(len({item.base_nodes for item in result.evaluated}), 6)
        self.assertEqual([item.base_nodes for item in result.history], [
            (("A", "N6"), ("B", "N2"), ("F", "N8")),
            (("A", "N4"), ("B", "N2"), ("F", "N8")),
        ])
        self.assertEqual(result.best.ranking_key[:3], reference.ranking_key[:3])
        self.assertEqual(original, grid_v1())

    def test_budget_counts_games_and_does_not_evaluate_partial_neighborhood(self):
        original = grid_v1()
        first = search_local(original, GRID_V1_CANDIDATE_SITES, max_evaluations=1)
        self.assertEqual(first.stop_reason, "budget")
        self.assertEqual(first.evaluations, 1)
        self.assertEqual(first.best, evaluate_placement(original))
        partial = search_local(original, GRID_V1_CANDIDATE_SITES, max_evaluations=4)
        self.assertEqual(partial.stop_reason, "budget")
        self.assertEqual(partial.evaluations, 4)
        self.assertEqual(partial.best.completed_patrols, 3)

    def test_local_optimum_can_be_worse_than_exhaustive_reference(self):
        original = grid_v1()
        trapped = next(item.config for item in rank_placements(original, GRID_V1_CANDIDATE_SITES)
                       if item.base_nodes == (("A", "N2"), ("B", "N8"), ("F", "N4")))
        result = search_local(trapped, GRID_V1_CANDIDATE_SITES, max_evaluations=10)
        self.assertEqual(result.stop_reason, "local_optimum")
        self.assertEqual(result.evaluations, 4)
        self.assertEqual(len(result.history), 1)
        self.assertEqual(result.best.ranking_key[:3], (-3, 72, 18))
        self.assertLess(rank_placements(original, GRID_V1_CANDIDATE_SITES)[0].ranking_key,
                        result.best.ranking_key)

    def test_local_search_rejects_invalid_budget_and_start(self):
        original = grid_v1()
        for budget in (0, -1, 1.5, True):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                search_local(original, GRID_V1_CANDIDATE_SITES, max_evaluations=budget)
        bad_start = replace(original, bases=tuple(
            replace(base, node_id="N0") if base.base_id == "A" else base
            for base in original.bases))
        with self.assertRaises(ValueError):
            search_local(bad_start, GRID_V1_CANDIDATE_SITES)
        overlapping = replace(original, bases=tuple(
            replace(base, node_id="N2") if base.base_id == "A" else base
            for base in original.bases))
        with self.assertRaises(ValueError):
            search_local(overlapping, GRID_V1_CANDIDATE_SITES)

    def test_all_24_placements_are_distinct_and_keep_game_rules_fixed(self):
        original = grid_v1()
        placements = enumerate_placements(original, GRID_V1_CANDIDATE_SITES)
        self.assertEqual(len(placements), 24)
        assignments = {tuple(base.node_id for base in config.bases) for config in placements}
        self.assertEqual(len(assignments), 24)
        self.assertIn(tuple(base.node_id for base in original.bases), assignments)
        for config in placements:
            self.assertEqual(len({base.node_id for base in config.bases}), 3)
            self.assertEqual(config.nodes, original.nodes)
            self.assertEqual(config.edges, original.edges)
            self.assertEqual(config.node_positions, original.node_positions)
            self.assertEqual(config.start_node, original.start_node)
            self.assertEqual(config.patrol_ids, original.patrol_ids)
            self.assertEqual(config.deadline, original.deadline)
            for before, after in zip(original.bases, config.bases):
                self.assertEqual(replace(after, node_id=before.node_id), before)
        self.assertEqual(grid_v1(), original)

    def test_baseline_and_best_are_reproducible_from_complete_games(self):
        original = grid_v1()
        baseline = evaluate_placement(original)
        self.assertEqual(baseline.ranking_key,
                         (-2, 75, 18, (("A", "N6"), ("B", "N2"), ("F", "N8"))))
        self.assertEqual(baseline.finish_times,
                         (("P1", 15), ("P2", 18), ("P3", None), ("P4", None)))
        ranked = rank_placements(original, GRID_V1_CANDIDATE_SITES)
        self.assertEqual(len(ranked), 24)
        self.assertEqual(sum(item.completed_patrols == 3 for item in ranked), 9)
        self.assertEqual(sum(item.completed_patrols == 2 for item in ranked), 15)
        self.assertEqual((ranked[0].completed_patrols, ranked[0].capped_finish_total,
                          ranked[0].queue_wait_total), (3, 69, 18))
        self.assertEqual(ranked[0].finish_times,
                         (("P1", 13), ("P2", 16), ("P3", 19), ("P4", None)))
        self.assertEqual([item.ranking_key[:3] for item in ranked[:3]], [(-3, 69, 18)] * 3)
        self.assertEqual(tuple(item.ranking_key for item in ranked),
                         tuple(sorted(item.ranking_key for item in ranked)))
        self.assertEqual(ranked, rank_placements(original, tuple(reversed(GRID_V1_CANDIDATE_SITES))))

    def test_rejects_invalid_candidate_coordinates_without_changing_config(self):
        original = grid_v1()
        invalid_sites = (("N2", "N4", "N6"), ("N2", "N4", "N4", "N8"),
                         ("N2", "N4", "N6", "missing"))
        for sites in invalid_sites:
            with self.subTest(sites=sites), self.assertRaises(ValueError):
                enumerate_placements(original, sites)
        missing_position = replace(original, node_positions=original.node_positions[:-1])
        with self.assertRaises(ValueError):
            enumerate_placements(missing_position, GRID_V1_CANDIDATE_SITES)
        duplicate_position = replace(original, node_positions=(
            *original.node_positions[:-1], NodePosition("N7", 2, 2)))
        with self.assertRaises(ValueError):
            enumerate_placements(duplicate_position, GRID_V1_CANDIDATE_SITES)
        with self.assertRaises(ValueError):
            enumerate_placements(replace(original, automatic_base_entry=True),
                                 GRID_V1_CANDIDATE_SITES)
        self.assertEqual(original, grid_v1())
