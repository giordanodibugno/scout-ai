"""Local web interface for running the Passi simulator."""

from argparse import ArgumentParser
from dataclasses import asdict, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit

from scout_ai.demo import format_event
from scout_ai.evaluate_passi import MCTS_ITERATIONS, policy_game
from scout_ai.passi_editor import EXTRA_BASE_IDS, configure_bases, editor_data
from scout_ai.domain import EventKind
from scout_ai.scenarios import PASSI_V1_CANDIDATE_SITES, passi_v1


POLICIES = {"nearest": "Base più vicina", "random": "Casuale", "mcts": "MCTS"}
ASSETS = Path(__file__).with_name("passi_assets")


def map_data():
    config = passi_v1()
    return {"positions": {p.node_id: [p.x, p.y] for p in config.node_positions},
            "edges": [asdict(edge) for edge in config.edges],
            "start": config.start_node, "patrols": config.patrol_ids, "deadline": config.deadline,
            "sites": PASSI_V1_CANDIDATE_SITES, "policies": POLICIES, "iterations": MCTS_ITERATIONS,
            "extra_base_ids": EXTRA_BASE_IDS, "editor": editor_data(config),
            "bases": {base.base_id: base.node_id for base in config.bases}}


def run_settings(request):
    config = passi_v1()
    if not isinstance(request, dict):
        raise ValueError("La richiesta deve contenere una configurazione.")
    config = configure_bases(config, request)
    policies = request.get("policies")
    if (not isinstance(policies, list) or not policies
            or not all(isinstance(p, str) and p in POLICIES for p in policies)
            or len(set(policies)) != len(policies)):
        raise ValueError("Seleziona almeno una strategia valida, senza duplicati.")
    seed = request.get("seed")
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("Il seme deve essere un intero tra 0 e 4294967295.")
    deadline = request.get("deadline", config.deadline)
    if type(deadline) is not int or deadline < 1:
        raise ValueError("Il tempo massimo deve essere un numero intero positivo di minuti.")
    config = replace(config, deadline=deadline)
    return config, policies, seed


def event_data(event, config):
    data = {**asdict(event), "description": format_event(event)}
    if event.kind in (EventKind.SERVICE_STARTED, EventKind.SERVICE_COMPLETED):
        base = next(b for b in config.bases if b.base_id == event.base_id)
        if event.kind == EventKind.SERVICE_STARTED:
            data["spent"] = sorted(base.consumed_items)
        else:
            data["received"] = sorted(base.reward_items)
    return data


def compare_games(config, policies, seed, *, live_policy=None, on_turn=None):
    games = []
    for policy in sorted(policies, key=lambda item: item != live_policy):
        notify = on_turn if policy == live_policy else None
        report, events = policy_game(config, policy, seed if policy in ("random", "mcts") else None,
                                     on_turn=notify)
        games.append({"report": report, "events": [event_data(event, config) for event in events]})
    games.sort(key=lambda game: policies.index(game["report"]["policy"]))
    return {"bases": {b.base_id: b.node_id for b in config.bases}, "seed": seed,
            "deadline": config.deadline, "starting_items": sorted(config.starting_items), "games": games}


def simulate(request):
    return compare_games(*run_settings(request))


class PassiHandler(BaseHTTPRequestHandler):
    def respond(self, status, mime, body):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json_response(self, status, value):
        self.respond(status, "application/json; charset=utf-8",
                     json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8"))

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/map":
            self.json_response(200, map_data())
            return
        resources = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                     "/style.css": ("style.css", "text/css")}
        if path not in resources:
            self.send_error(404)
            return
        name, mime = resources[path]
        self.respond(200, mime + "; charset=utf-8", (ASSETS / name).read_bytes())

    def do_POST(self):
        if self.path not in ("/api/run", "/api/live"):
            self.send_error(404)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 262144:
                raise ValueError("Dimensione della richiesta non valida.")
            request = json.loads(self.rfile.read(length))
            config, policies, seed = run_settings(request)
            if self.path == "/api/live":
                live_policy = request.get("live_policy", policies[0])
                if live_policy not in policies:
                    raise ValueError("Seleziona per la diretta una delle strategie in gara.")
        except ValueError as error:
            self.json_response(400, {"error": str(error)})
            return
        if self.path == "/api/run":
            self.json_response(200, compare_games(config, policies, seed))
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        cursor = 0
        frame_ms = 500

        def send(message):
            self.wfile.write((json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8"))
            self.wfile.flush()

        def publish_turn(state):
            nonlocal cursor
            events = [event_data(event, config) for event in state.events[cursor:]]
            cursor = len(state.events)
            send({"type": "turn", "minute": state.time, "events": events})
            sleep(frame_ms / 1000)

        try:
            send({"type": "start", "policy": live_policy, "frame_ms": frame_ms})
            result = compare_games(config, policies, seed, live_policy=live_policy, on_turn=publish_turn)
            send({"type": "result", "result": result})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return


def main():
    parser = ArgumentParser(description="Interfaccia locale per le partite ai Passi.")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), PassiHandler) as server:
        print(f"Scout AI · http://127.0.0.1:{server.server_port}/  (Ctrl+C per chiudere)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
