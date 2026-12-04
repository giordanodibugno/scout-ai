"""Test generati con AI per verificare nodi e transizioni dell'albero.

Controllano la traccia manuale, la simulazione delle altre pattuglie,
l'indipendenza dei rami e i confini fra decisione, completamento e timeout.
"""

from dataclasses import replace
import unittest

from scout_ai.decisions import choose_greedy_base
from scout_ai.domain import GameStatus, PatrolMode, create_initial_state
from scout_ai.rollouts import simulate_rollout
from scout_ai.runner import RunState, advance_run, clone_run, create_run
from scout_ai.scenarios import deterministic_v1, grid_v1
from scout_ai.search_tree import advance_to_next_decision, create_root, expand_node


class SearchTreeTests(unittest.TestCase):
    def test_a_reaches_next_decision_after_service_and_preserves_other_patrols(self):
        source = create_run(grid_v1())
        before = clone_run(source)
        root = create_root(source, "P1")
        self.assertEqual(root.available_actions, ("A", "B"))
        child = expand_node(root, "A")
        game = child.run.game
        p1 = game.patrols["P1"]
        self.assertEqual(game.time, 4)  # 2 minutes travel + 2 service.
        self.assertEqual(p1.location, "N6")
        self.assertEqual(p1.mode, PatrolMode.IDLE)
        self.assertEqual(p1.completed_bases, {"A"})
        self.assertEqual(p1.inventory, {"token"})
        self.assertNotIn("P1", child.run.targets)
        self.assertEqual(game.bases["A"].queue, ["P2", "P3", "P4"])
        self.assertIsNone(game.bases["A"].occupant)
        self.assertTrue(all(game.patrols[p].mode == PatrolMode.QUEUED
                            for p in ("P2", "P3", "P4")))
        self.assertEqual(child.available_actions, ("B",))
        self.assertIs(child.parent, root)
        self.assertIs(root.children["A"], child)
        self.assertEqual(child.incoming_base_id, "A")
        self.assertEqual(root.untried_actions, ("B",))
        self.assertEqual((root.visits, root.total_reward, child.visits, child.total_reward),
                         (0, 0, 0, 0))
        self.assertEqual(source, before)
        self.assertEqual(root.run, before)

    def test_alternative_branches_and_mutable_collections_are_independent(self):
        source = create_run(grid_v1())
        root = create_root(source, "P1")
        a = expand_node(root, "A")
        a_before = clone_run(a.run)
        b = expand_node(root, "B")
        self.assertEqual(b.run.game.time, 5)
        self.assertEqual(b.run.game.patrols["P1"].completed_bases, {"B"})
        self.assertEqual(b.run.game.patrols["P1"].inventory, {"map"})
        self.assertEqual(root.untried_actions, ())
        b.run.game.patrols["P1"].inventory.clear()
        b.run.game.bases["A"].queue.clear()
        b.run.game.events.clear()
        b.run.targets.clear()
        self.assertEqual(a.run, a_before)
        self.assertEqual(root.run, source)

    def test_full_branch_matches_rollout_and_stops_when_own_patrol_finishes(self):
        source = create_run(grid_v1())
        node = create_root(source, "P1")
        for base, minute in (("A", 4), ("B", 11), ("F", 15)):
            node = expand_node(node, base)
            self.assertEqual(node.run.game.time, minute)
        self.assertTrue(node.is_terminal)
        self.assertEqual(node.run.game.status, GameStatus.RUNNING)
        self.assertEqual(node.run.game.patrols["P1"].finish_time, 15)
        self.assertEqual(node.available_actions, ())
        self.assertEqual(node.untried_actions, ())
        self.assertEqual(tuple(node.run.game.events),
                         simulate_rollout(source, "P1", "A").events)
        terminal_root = create_root(node.run, "P1")
        self.assertTrue(terminal_root.is_terminal)
        with self.assertRaises(ValueError):
            expand_node(node, "F")

    def test_preserves_existing_commitments_and_can_start_midgame(self):
        source = create_run(grid_v1())
        source.targets["P2"] = next(b for b in source.game.config.bases if b.base_id == "B")
        before = clone_run(source)
        branch = advance_to_next_decision(source, "P1", "A")
        self.assertEqual(branch.game.bases["B"].occupant, "P2")
        self.assertEqual(source, before)
        middle = clone_run(branch)
        child = expand_node(create_root(branch, "P1"), "B")
        self.assertEqual(child.run.game.patrols["P1"].completed_bases, {"A", "B"})
        self.assertEqual(child.available_actions, ("F",))
        self.assertEqual(branch, middle)

    def test_timeout_during_travel_queue_service_and_success_at_deadline(self):
        for deadline, pid, old_mode in ((1, "P1", PatrolMode.IDLE),
                                        (1, "P1", PatrolMode.TRAVELING),
                                        (3, "P1", PatrolMode.SERVING),
                                        (3, "P2", PatrolMode.QUEUED)):
            with self.subTest(deadline=deadline, patrol=pid, mode=old_mode):
                config = replace(grid_v1(), deadline=deadline)
                if old_mode == PatrolMode.TRAVELING:
                    # With one-minute edges, arrival happens before timeout at t=1.
                    config = replace(config, edges=tuple(
                        replace(e, travel_time=2) for e in config.edges))
                root = create_root(create_run(config), pid)
                child = expand_node(root, "A")
                self.assertTrue(child.is_terminal)
                self.assertEqual(child.run.game.time, deadline)
                self.assertEqual(child.run.game.status, GameStatus.TIMED_OUT)
                patrol = child.run.game.patrols[pid]
                self.assertIsNone(patrol.finish_time)
                self.assertEqual(patrol.mode_before_timeout, old_mode)
                with self.assertRaises(ValueError):
                    advance_to_next_decision(child.run, pid, "B")
        node = create_root(create_run(replace(grid_v1(), deadline=15)), "P1")
        for base in ("A", "B", "F"):
            node = expand_node(node, base)
        self.assertTrue(node.is_terminal)
        self.assertEqual(node.run.game.patrols["P1"].finish_time, 15)

    def test_no_candidates_means_one_minute_wait_not_terminal_or_optional_wait(self):
        config = grid_v1()
        blocked = replace(config, deadline=2, bases=tuple(
            replace(b, required_items=frozenset({"missing"})) for b in config.bases))
        root = create_root(create_run(blocked), "P1")
        self.assertFalse(root.is_terminal)
        self.assertEqual(root.available_actions, (None,))
        first = expand_node(root, None)
        self.assertEqual(first.run.game.time, 1)
        self.assertFalse(first.is_terminal)
        self.assertEqual(first.run.game.patrols["P1"].location, "N0")
        last = expand_node(first, None)
        self.assertTrue(last.is_terminal)
        self.assertEqual(last.run.game.time, 2)
        self.assertEqual(last.available_actions, ())
        with self.assertRaises(ValueError):
            advance_to_next_decision(create_run(config), "P1", None)

    def test_same_node_base_and_long_edges_do_not_create_premature_decisions(self):
        config = replace(grid_v1(), start_node="N6", patrol_ids=("P1",))
        child = expand_node(create_root(create_run(config), "P1"), "A")
        self.assertEqual(child.run.game.time, 2)
        config = grid_v1()
        config = replace(config, patrol_ids=("P1",), edges=tuple(
            replace(e, travel_time=3) if (e.origin, e.destination) == ("N0", "N3")
            else e for e in config.edges))
        child = expand_node(create_root(create_run(config), "P1"), "A")
        self.assertEqual(child.run.game.time, 6)
        self.assertEqual(child.run.game.patrols["P1"].completed_bases, {"A"})

    def test_invalid_boundaries_and_expansions_leave_source_and_tree_unchanged(self):
        source = create_run(grid_v1())
        before = clone_run(source)
        root = create_root(source, "P1")
        for action in ("F", "unknown", None):
            with self.assertRaises(ValueError):
                expand_node(root, action)
        self.assertEqual(root.children, {})
        child = expand_node(root, "A")
        with self.assertRaises(ValueError):
            expand_node(root, "A")
        self.assertEqual(root.children, {"A": child})
        self.assertEqual(root.run, before)
        self.assertEqual(source, before)
        with self.assertRaises(ValueError):
            create_root(source, "unknown")
        with self.assertRaises(ValueError):
            create_root(RunState(create_initial_state(deterministic_v1())), "P1")
        for _ in range(3):
            advance_run(source, choose_greedy_base)
            snapshot = clone_run(source)
            with self.assertRaises(ValueError):
                create_root(source, "P1")
            self.assertEqual(source, snapshot)
