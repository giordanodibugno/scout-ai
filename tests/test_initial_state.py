"""Test generati con AI come supporto alla verifica di correttezza del codice.

Verificano che configurazione e stato iniziale rispettino SPEC.md e che i dati
modificabili di pattuglie, basi e partite siano indipendenti. Aiutano a rilevare
errori e regressioni; non verificano ancora lo svolgimento della partita e non
costituiscono una prova generale di correttezza.
"""

import unittest

from scout_ai.domain import GameStatus, PatrolMode, create_initial_state
from scout_ai.scenarios import deterministic_v1


class InitialStateTests(unittest.TestCase):
    def test_scenario_matches_specification(self) -> None:
        config = deterministic_v1()
        self.assertEqual(config.scenario_id, "deterministic_v1")
        self.assertEqual(set(config.nodes), {"S", "A", "B", "F"})
        self.assertEqual(config.start_node, "S")
        self.assertEqual(config.deadline, 20)
        self.assertTrue(config.automatic_base_entry)
        self.assertEqual(config.final_base_id, "F")
        self.assertEqual(config.patrol_ids, ("P1", "P2", "P3", "P4"))
        self.assertEqual(
            {(edge.origin, edge.destination, edge.travel_time) for edge in config.edges},
            {("S", "A", 1), ("S", "B", 1), ("S", "F", 1)},
        )
        self.assertEqual(len(config.edges), 3)
        bases = {base.base_id: base for base in config.bases}
        self.assertEqual(set(bases), {"A", "B", "F"})
        self.assertEqual(len(config.bases), 3)
        self.assertTrue(all(base.node_id == base.base_id for base in config.bases))
        self.assertEqual(
            {key: base.duration for key, base in bases.items()},
            {"A": 2, "B": 3, "F": 2},
        )
        self.assertTrue(all(base.capacity == 1 for base in bases.values()))
        for base_id, item in (("A", "token"), ("B", "map")):
            with self.subTest(base=base_id):
                base = bases[base_id]
                self.assertEqual(base.reward_items, {item})
                self.assertFalse(base.prerequisites)
                self.assertFalse(base.required_items)
                self.assertFalse(base.consumed_items)
        final = bases["F"]
        self.assertEqual(final.prerequisites, {"A", "B"})
        self.assertEqual(final.required_items, {"token", "map"})
        self.assertEqual(final.consumed_items, {"token"})
        self.assertFalse(final.reward_items)

    def test_initial_state_has_four_idle_patrols_and_empty_bases(self) -> None:
        state = create_initial_state(deterministic_v1())
        self.assertEqual(state.time, 0)
        self.assertEqual(state.status, GameStatus.RUNNING)
        self.assertIsNone(state.ended_at)
        self.assertEqual(set(state.patrols), {"P1", "P2", "P3", "P4"})
        for patrol_id, patrol in state.patrols.items():
            with self.subTest(patrol=patrol_id):
                self.assertEqual(patrol.patrol_id, patrol_id)
                self.assertEqual(patrol.location, "S")
                self.assertEqual(patrol.mode, PatrolMode.IDLE)
                self.assertEqual(patrol.next_decision_time, 0)
                self.assertFalse(patrol.inventory)
                self.assertFalse(patrol.completed_bases)
                self.assertIsNone(patrol.finish_time)
                self.assertIsNone(patrol.queue_arrival_time)
                self.assertIsNone(patrol.service_end_time)
                self.assertIsNone(patrol.mode_before_timeout)
        self.assertEqual(set(state.bases), {"A", "B", "F"})
        for base_id, base in state.bases.items():
            with self.subTest(base=base_id):
                self.assertEqual(base.base_id, base_id)
                self.assertEqual(base.queue, [])
                self.assertIsNone(base.occupant)

    def test_patrols_and_bases_do_not_share_mutable_collections(self) -> None:
        state = create_initial_state(deterministic_v1())
        state.patrols["P1"].inventory.add("token")
        state.patrols["P1"].completed_bases.add("A")
        state.bases["A"].queue.append("P2")
        for patrol_id in ("P2", "P3", "P4"):
            self.assertFalse(state.patrols[patrol_id].inventory)
            self.assertFalse(state.patrols[patrol_id].completed_bases)
        self.assertEqual(state.bases["B"].queue, [])
        self.assertEqual(state.bases["F"].queue, [])

    def test_games_share_only_the_immutable_configuration(self) -> None:
        config = deterministic_v1()
        first = create_initial_state(config)
        second = create_initial_state(config)
        self.assertIs(first.config, config)
        self.assertIs(second.config, config)
        first.time = 1
        first.patrols["P1"].inventory.add("token")
        first.patrols["P1"].completed_bases.add("A")
        first.patrols["P1"].location = "A"
        first.bases["A"].queue.append("P2")
        first.bases["A"].occupant = "P1"
        self.assertEqual(second.time, 0)
        self.assertEqual(second.patrols["P1"].location, "S")
        self.assertFalse(second.patrols["P1"].inventory)
        self.assertFalse(second.patrols["P1"].completed_bases)
        self.assertEqual(second.bases["A"].queue, [])
        self.assertIsNone(second.bases["A"].occupant)


if __name__ == "__main__":
    unittest.main()
