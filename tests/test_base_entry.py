"""Test generati con AI a supporto della distinzione movimento/ingresso.

Verificano transito libero, accesso esplicito, code per istante di richiesta,
validazione atomica e identita delle basi separata dai nodi. Le rotte complete
sono prescritte e confrontate con il riferimento manuale, senza politiche AI.
"""

from copy import deepcopy
from dataclasses import replace
import unittest

from scout_ai.demo import run_explicit_entry_game, run_prescribed_game
from scout_ai.domain import (
    EnterBase, EventKind, GameStatus, Move, PatrolMode, Wait, create_initial_state,
)
from scout_ai.evaluation import evaluate_game
from scout_ai.scenarios import deterministic_v1, explicit_entry_v1
from scout_ai.simulator import (
    advance_time, ready_patrol_ids, start_enter_base, start_move, start_services,
    start_wait, step,
)


class BaseEntryTests(unittest.TestCase):
    def assert_entry_rejected(self, state, patrol_id, action) -> None:
        before = deepcopy(state)
        with self.assertRaises(ValueError):
            start_enter_base(state, patrol_id, action)
        self.assertEqual(state, before)

    def test_configuration_separates_base_identity_and_node(self) -> None:
        config = explicit_entry_v1()
        self.assertFalse(config.automatic_base_entry)
        self.assertEqual(config.final_base_id, "F")
        self.assertEqual({base.base_id: base.node_id for base in config.bases},
                         {"A": "N1", "B": "N2", "F": "N3"})
        state = create_initial_state(config)
        self.assertEqual(set(state.bases), {"A", "B", "F"})
        self.assertEqual(set(config.nodes), {"S", "N1", "N2", "N3"})

    def test_explicit_demo_runs_real_entries_and_preserves_manual_report(self) -> None:
        state = run_explicit_entry_game()
        self.assertEqual(state.config.scenario_id, "explicit_entry_v1")
        self.assertFalse(state.config.automatic_base_entry)
        self.assertTrue(all(patrol.location == "N3" for patrol in state.patrols.values()))
        self.assertEqual([event.kind for event in state.events[:12]],
                         [EventKind.MOVE_STARTED] * 4 + [EventKind.ARRIVED] * 4
                         + [EventKind.QUEUE_ENTERED] * 4)
        self.assertEqual(evaluate_game(state), evaluate_game(run_prescribed_game()))

    def test_arrival_leaves_patrols_free_and_service_requires_an_entry_choice(self) -> None:
        state = create_initial_state(explicit_entry_v1())
        step(state, {patrol_id: Move("N1") for patrol_id in state.patrols})
        self.assertEqual(state.time, 1)
        self.assertEqual(ready_patrol_ids(state), ("P1", "P2", "P3", "P4"))
        self.assertTrue(all(patrol.location == "N1" and patrol.mode == PatrolMode.IDLE
                            for patrol in state.patrols.values()))
        before = deepcopy(state)
        start_services(state)
        self.assertEqual(state, before)
        self.assertFalse(any(event.kind == EventKind.QUEUE_ENTERED for event in state.events))
        step(state, {patrol_id: EnterBase("A") for patrol_id in state.patrols})
        self.assertEqual(state.time, 2)
        self.assertEqual(state.bases["A"].occupant, "P1")
        self.assertEqual(state.bases["A"].queue, ["P2", "P3", "P4"])
        self.assertEqual(state.patrols["P1"].service_end_time, 3)
        self.assertEqual([event.kind for event in state.events if event.time == 1],
                         [EventKind.ARRIVED] * 4 + [EventKind.QUEUE_ENTERED] * 4
                         + [EventKind.SERVICE_STARTED])

    def test_transit_through_final_node_requires_no_items_or_service(self) -> None:
        state = create_initial_state(replace(explicit_entry_v1(), patrol_ids=("P1",)))
        step(state, {"P1": Move("N3")})
        self.assertEqual(state.patrols["P1"].mode, PatrolMode.IDLE)
        self.assert_entry_rejected(state, "P1", EnterBase("F"))
        step(state, {"P1": Move("S")})
        self.assertEqual(state.patrols["P1"].location, "S")
        self.assertEqual(state.patrols["P1"].completed_bases, set())
        self.assertEqual(state.patrols["P1"].inventory, set())
        self.assertEqual(state.bases["F"].queue, [])

    def test_primitive_entry_preserves_time_position_and_items_until_service(self) -> None:
        state = create_initial_state(explicit_entry_v1())
        patrol = state.patrols["P1"]
        patrol.completed_bases = {"A", "B"}
        patrol.inventory = {"token", "map"}
        start_move(state, "P1", Move("N3"))
        advance_time(state)
        start_enter_base(state, "P1", EnterBase("F"))
        self.assertEqual(state.time, 1)
        self.assertEqual(patrol.location, "N3")
        self.assertEqual(patrol.mode, PatrolMode.QUEUED)
        self.assertEqual(patrol.queue_arrival_time, 1)
        self.assertEqual(patrol.inventory, {"token", "map"})
        self.assertIsNone(state.bases["F"].occupant)
        start_services(state)
        self.assertEqual(patrol.inventory, {"map"})
        self.assertEqual(patrol.service_end_time, 3)

    def test_wrong_node_unknown_base_and_invalid_primitive_action_are_rejected(self) -> None:
        state = create_initial_state(explicit_entry_v1())
        for action in (EnterBase("A"), EnterBase("unknown"), Move("N1"), Wait()):
            with self.subTest(action=action):
                self.assert_entry_rejected(state, "P1", action)
        self.assert_entry_rejected(state, "unknown", EnterBase("A"))
        self.assert_entry_rejected(create_initial_state(deterministic_v1()),
                                   "P1", EnterBase("A"))

    def test_entry_checks_completed_bases_prerequisites_and_items(self) -> None:
        for missing in ("A", "B", "token", "map", "already_completed"):
            with self.subTest(missing=missing):
                state = create_initial_state(explicit_entry_v1())
                start_move(state, "P1", Move("N3"))
                advance_time(state)
                patrol = state.patrols["P1"]
                patrol.completed_bases = {"A", "B"}
                patrol.inventory = {"token", "map"}
                if missing in ("A", "B"):
                    patrol.completed_bases.remove(missing)
                elif missing in ("token", "map"):
                    patrol.inventory.remove(missing)
                else:
                    patrol.completed_bases.add("F")
                self.assert_entry_rejected(state, "P1", EnterBase("F"))

    def test_busy_waiting_and_closed_patrols_cannot_enter(self) -> None:
        state = create_initial_state(explicit_entry_v1())
        start_move(state, "P1", Move("N1"))
        self.assert_entry_rejected(state, "P1", EnterBase("A"))
        advance_time(state)
        start_wait(state, "P1", Wait())
        self.assert_entry_rejected(state, "P1", EnterBase("A"))
        advance_time(state)
        start_enter_base(state, "P1", EnterBase("A"))
        self.assert_entry_rejected(state, "P1", EnterBase("A"))
        start_services(state)
        self.assert_entry_rejected(state, "P1", EnterBase("A"))
        closed = create_initial_state(replace(explicit_entry_v1(), deadline=1))
        step(closed, {patrol_id: Move("N1") for patrol_id in closed.patrols})
        self.assertEqual(closed.patrols["P1"].mode_before_timeout, PatrolMode.IDLE)
        self.assert_entry_rejected(closed, "P1", EnterBase("A"))
        self.assertFalse(any(event.kind == EventKind.QUEUE_ENTERED for event in closed.events))

    def test_mixed_turn_is_atomic_and_independent_of_dictionary_order(self) -> None:
        config = replace(explicit_entry_v1(), start_node="N1")
        first = create_initial_state(config)
        decisions = {"P1": Move("S"), "P2": Wait(), "P3": EnterBase("A"),
                     "P4": EnterBase("F")}
        before = deepcopy(first)
        with self.assertRaises(ValueError):
            step(first, decisions)
        self.assertEqual(first, before)
        decisions["P4"] = EnterBase("A")
        second = create_initial_state(config)
        second.patrols = dict(reversed(list(second.patrols.items())))
        step(first, decisions)
        step(second, dict(reversed(list(decisions.items()))))
        self.assertEqual(first, second)
        self.assertEqual(first.bases["A"].occupant, "P3")
        self.assertEqual(first.bases["A"].queue, ["P4"])
        self.assertEqual(first.patrols["P3"].service_end_time, 2)
        self.assertEqual(first.patrols["P1"].location, "S")

    def test_queue_uses_request_time_then_id_not_time_spent_near_base(self) -> None:
        state = create_initial_state(replace(explicit_entry_v1(), start_node="N1"))
        start_enter_base(state, "P4", EnterBase("A"))
        start_enter_base(state, "P2", EnterBase("A"))
        self.assertEqual(state.bases["A"].queue, ["P2", "P4"])
        advance_time(state)
        start_enter_base(state, "P1", EnterBase("A"))
        self.assertEqual(state.bases["A"].queue, ["P2", "P4", "P1"])
        start_services(state)
        self.assertEqual(state.bases["A"].occupant, "P2")

    def test_completed_base_node_can_be_revisited_without_repeating_the_proof(self) -> None:
        state = create_initial_state(replace(explicit_entry_v1(), patrol_ids=("P1",)))
        step(state, {"P1": Move("N1")})
        step(state, {"P1": EnterBase("A")})
        step(state, {})
        step(state, {"P1": Move("S")})
        step(state, {"P1": Move("N1")})
        self.assertEqual(state.patrols["P1"].mode, PatrolMode.IDLE)
        self.assertEqual(state.patrols["P1"].inventory, {"token"})
        self.assert_entry_rejected(state, "P1", EnterBase("A"))

    def test_two_bases_at_same_node_are_selected_by_base_id(self) -> None:
        config = explicit_entry_v1()
        config = replace(config, patrol_ids=("P1",), bases=(
            config.bases[0], replace(config.bases[1], node_id="N1"), config.bases[2],
        ))
        state = create_initial_state(config)
        step(state, {"P1": Move("N1")})
        step(state, {"P1": EnterBase("B")})
        self.assertIsNone(state.bases["A"].occupant)
        self.assertEqual(state.bases["B"].occupant, "P1")
        while state.time < 4:
            step(state, {})
        self.assertEqual(state.patrols["P1"].inventory, {"map"})
        step(state, {"P1": EnterBase("A")})
        self.assertEqual(state.bases["A"].occupant, "P1")
        self.assertEqual(state.patrols["P1"].location, "N1")

    def test_final_base_is_identified_by_configuration_not_letter_f(self) -> None:
        config = explicit_entry_v1()
        config = replace(config, patrol_ids=("P1",), final_base_id="GOAL", bases=(
            *config.bases[:2], replace(config.bases[2], base_id="GOAL"),
        ))
        state = create_initial_state(config)
        state.patrols["P1"].completed_bases = {"A", "B"}
        state.patrols["P1"].inventory = {"token", "map"}
        step(state, {"P1": Move("N3")})
        step(state, {"P1": EnterBase("GOAL")})
        step(state, {})
        self.assertEqual(state.status, GameStatus.COMPLETED)
        self.assertEqual(state.patrols["P1"].finish_time, 3)
        self.assertIn("GOAL", state.patrols["P1"].completed_bases)

    def test_prescribed_routes_keep_manual_metrics_with_immediate_explicit_entry(self) -> None:
        routes = {"P1": ("A", "B", "F"), "P2": ("A", "B", "F"),
                  "P3": ("B", "A", "F"), "P4": ("B", "A", "F")}
        for deadline in (20, 18, 17):
            reports = []
            for factory in (deterministic_v1, explicit_entry_v1):
                state = create_initial_state(replace(factory(), deadline=deadline))
                locations = {base.base_id: base.node_id for base in state.config.bases}
                while state.status == GameStatus.RUNNING:
                    decisions = {}
                    for patrol_id in ready_patrol_ids(state):
                        patrol = state.patrols[patrol_id]
                        target = next(base_id for base_id in routes[patrol_id]
                                      if base_id not in patrol.completed_bases)
                        if patrol.location == locations[target]:
                            decisions[patrol_id] = EnterBase(target)
                        elif patrol.location == "S":
                            decisions[patrol_id] = Move(locations[target])
                        else:
                            decisions[patrol_id] = Move("S")
                    step(state, decisions)
                reports.append(evaluate_game(state))
            with self.subTest(deadline=deadline):
                self.assertEqual(reports[0], reports[1])
                self.assertEqual(reports[1].ended_at, min(deadline, 18))


if __name__ == "__main__":
    unittest.main()
