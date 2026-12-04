"""Test generati con AI per verificare configurazione e risultati dell'interfaccia."""

import unittest
import json
from http.server import ThreadingHTTPServer
from threading import Event, Thread
from unittest.mock import patch
from urllib.request import Request, urlopen

from scout_ai.domain import create_initial_state
from scout_ai.passi_ui import POLICIES, PassiHandler, map_data, run_settings, simulate


class PassiInterfaceTests(unittest.TestCase):
    def test_interactive_choices_match_the_three_demo_policies(self):
        data = map_data()
        self.assertEqual(set(data["policies"]), {"nearest", "random", "mcts"})
        for retired in ("queue", "greedy"):
            with self.subTest(policy=retired), self.assertRaises(ValueError):
                simulate({"bases": data["bases"], "policies": [retired], "seed": 0})

    def test_explicit_editor_defaults_match_original_poster_scenario(self):
        data = map_data()
        request = {"bases": data["bases"], "policies": ["nearest"], "seed": 0}
        self.assertEqual(run_settings(request), run_settings(request | {"editor": data["editor"]}))

    def test_eight_base_chain_spends_and_awards_personal_items(self):
        order = ["A", "B", "C", "D", "E", "G", "H", "F"]
        objects = ["foglio", "bussola", "corda", "mappa", "lanterna", "chiave", "indizio", "sigillo", "medaglia"]
        request = {"bases": dict(zip(order, map_data()["sites"])), "seed": 0,
                   "policies": ["nearest"], "deadline": 120,
                   "editor": {"items": objects, "starting_items": objects[:1], "final_prerequisites": [],
                              "rules": {b: {"required_items": [objects[i]], "consumed_items": [objects[i]],
                                            "reward_items": [objects[i + 1]]} for i, b in enumerate(order)}}}
        config, _, _ = run_settings(request)
        state = create_initial_state(config)
        state.patrols["P1"].inventory.clear()
        self.assertEqual(state.patrols["P2"].inventory, {"foglio"})
        result = simulate(request)
        game, = result["games"]
        self.assertEqual(game["report"]["completed_patrols"], 4)
        for patrol in config.patrol_ids:
            visits = [e for e in game["events"] if e["patrol_id"] == patrol and "received" in e]
            entries = [e for e in game["events"] if e["patrol_id"] == patrol and "spent" in e]
            self.assertEqual([e["base_id"] for e in visits], order)
            self.assertEqual([e["spent"] for e in entries], [[item] for item in objects[:-1]])
            self.assertEqual([e["received"] for e in visits], [[item] for item in objects[1:]])
        request["editor"]["starting_items"] = []
        self.assertEqual(simulate(request)["games"][0]["report"]["completed_patrols"], 0)

    def test_rejects_unknown_items_invalid_consumption_and_missing_base_rules(self):
        data = map_data()
        request = {"bases": data["bases"], "policies": ["nearest"], "seed": 1}
        for changes in ({"starting_items": ["unknown"]}, {"items": ["map", "map"]},
                        {"rules": {}}, {"final_prerequisites": ["F"]}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                simulate(request | {"editor": data["editor"] | changes})
        data["editor"]["rules"]["A"]["consumed_items"] = ["map"]
        with self.assertRaises(ValueError):
            simulate(request | {"editor": data["editor"]})

    def test_custom_deadline_stops_on_timeout_or_last_completion(self):
        request = {"bases": map_data()["bases"], "policies": ["nearest"], "seed": 0}
        for deadline in (1, 18, 19, 30):
            result = simulate(request | {"deadline": deadline})
            report = result["games"][0]["report"]
            self.assertEqual(result["deadline"], deadline)
            if deadline < 30:
                self.assertEqual(report["ended_at"], deadline)
                self.assertEqual(report["completed_patrols"], int(deadline == 19))
            else:
                self.assertEqual(report["completed_patrols"], 4)
                self.assertLess(report["ended_at"], deadline)

    def test_live_mcts_sends_real_turns_before_closure_and_preserves_comparison(self):
        request = {"bases": map_data()["bases"], "policies": ["random", "mcts"], "seed": 3,
                   "deadline": 6, "live_policy": "mcts"}
        endpoint = ThreadingHTTPServer(("127.0.0.1", 0), PassiHandler)
        worker = Thread(target=endpoint.serve_forever, daemon=True)
        worker.start()
        release = Event()
        try:
            with patch("scout_ai.passi_ui.sleep", lambda _: release.wait(4)):
                req = Request(f"http://127.0.0.1:{endpoint.server_port}/api/live",
                              data=json.dumps(request).encode(), headers={"Content-Type": "application/json"})
                with urlopen(req, timeout=5) as stream:
                    self.assertEqual(json.loads(stream.readline())["policy"], "mcts")
                    first_turn = json.loads(stream.readline())
                    self.assertEqual(first_turn["minute"], 1)
                    release.set()
                    *turns, final = [json.loads(line) for line in stream]
        finally:
            release.set()
            endpoint.shutdown()
            endpoint.server_close()
            worker.join()
        turns.insert(0, first_turn)
        self.assertEqual([t["minute"] for t in turns], list(range(1, 7)))
        games = final["result"]["games"]
        self.assertEqual([g["report"]["policy"] for g in games], request["policies"])
        self.assertEqual([e for t in turns for e in t["events"]], games[1]["events"])
        for game, expected in zip(games, simulate(request)["games"]):
            self.assertEqual(game["events"], expected["events"])

    def test_poster_layouts_match_reference_games(self):
        request = {"bases": map_data()["bases"], "policies": ["nearest"], "seed": 0}
        for site, expected in (("C6", [19, None, None, None]), ("C4", [17, 20, None, None])):
            request["bases"]["F"] = site
            game, = simulate(request)["games"]
            self.assertEqual([p["finish_time"] for p in game["report"]["patrols"]], expected)
            self.assertEqual(game["report"]["total_queue_wait_time"], 18)
            self.assertEqual(game["events"][-1]["time"], 20)
        self.assertEqual(map_data()["bases"]["F"], "C6")

    def test_arbitrary_valid_placement_works_for_all_policies_and_replays(self):
        request = {"bases": {"A": "C2", "B": "C7", "F": "C1"},
                   "policies": list(POLICIES), "seed": 14}
        first = simulate(request)
        self.assertEqual(first["bases"], request["bases"])
        self.assertEqual([game["report"]["policy"] for game in first["games"]], list(POLICIES))
        for original, repeated in zip(first["games"], simulate(request)["games"]):
            self.assertEqual(original["events"], repeated["events"])

    def test_rejects_invalid_run_requests(self):
        valid = {"bases": map_data()["bases"], "policies": ["nearest"], "seed": 0}
        for invalid in ({"bases": {"A": "P", "B": "C3", "F": "C4"}},
                        {"bases": {"A": "C3", "B": "C3", "F": "C4"}},
                        {"bases": {"A": "C3"}}, {"policies": []}, {"policies": ["other"]},
                        {"policies": ["nearest", "nearest"]}, {"seed": 0.5},
                        {"deadline": 0}, {"deadline": -1}, {"deadline": True}, {"deadline": 2.5}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                simulate(valid | invalid)
