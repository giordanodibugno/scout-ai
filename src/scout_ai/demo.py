"""Run a scout game and present its events and results."""

from argparse import ArgumentParser

from scout_ai.decisions import (
    choose_greedy_base, choose_nearest_base, choose_queue_aware_base, make_random_selector,
)

from scout_ai.domain import (
    BaseConfig, EventKind, GameConfig, GameEvent, GameState, GameStatus, Move, create_initial_state,
)
from scout_ai.evaluation import GameReport, evaluate_game
from scout_ai.mcts import DEFAULT_ITERATIONS, SearchResult, run_mcts_game
from scout_ai.runner import run_game
from scout_ai.scenarios import deterministic_v1, explicit_entry_v1, grid_v1, passi_v1
from scout_ai.simulator import step


def format_event(event: GameEvent) -> str:
    """Describe one valid simulator event without changing it or the game."""
    match event.kind:
        case EventKind.MOVE_STARTED:
            message = f"{event.patrol_id} parte da {event.origin} verso {event.destination}"
        case EventKind.ARRIVED:
            message = f"{event.patrol_id} arriva in {event.destination}"
        case EventKind.QUEUE_ENTERED:
            message = f"{event.patrol_id} entra in coda alla base {event.base_id}"
        case EventKind.QUEUE_LEFT:
            message = f"{event.patrol_id} lascia la coda alla base {event.base_id}"
        case EventKind.WAIT_STARTED:
            message = f"{event.patrol_id} attende un minuto in {event.origin}"
        case EventKind.SERVICE_STARTED:
            message = f"{event.patrol_id} inizia la prova {event.base_id}"
        case EventKind.SERVICE_COMPLETED:
            message = f"{event.patrol_id} completa la prova {event.base_id}"
        case EventKind.PATROL_COMPLETED:
            message = f"{event.patrol_id} completa la missione finale"
        case EventKind.PATROL_TIMED_OUT:
            message = f"Tempo scaduto per {event.patrol_id}: missione incompleta"
        case EventKind.GAME_COMPLETED:
            message = "Partita conclusa: tutte le pattuglie hanno completato"
        case EventKind.GAME_TIMED_OUT:
            message = "Partita terminata per scadenza del tempo"
        case _:
            raise ValueError(f"Unsupported event kind: {event.kind}.")
    return f"[{event.time:02d}] {message}"


def run_prescribed_game() -> GameState:
    """Run the fixed decisions from the manual example in SPEC.md."""
    state = create_initial_state(deterministic_v1())

    departures = {
        0: {"P1": "A", "P2": "A", "P3": "B", "P4": "B"},
        3: {"P1": "S"},
        4: {"P1": "B", "P3": "S"},
        5: {"P2": "S", "P3": "A"},
        6: {"P2": "B"},
        7: {"P4": "S"},
        8: {"P3": "S", "P4": "A"},
        9: {"P3": "F"},
        10: {"P1": "S"},
        11: {"P1": "F", "P4": "S"},
        12: {"P4": "F"},
        13: {"P2": "S"},
        14: {"P2": "F"},
    }

    while state.status == GameStatus.RUNNING:
        destinations = departures.get(state.time, {})
        decisions = {
            patrol_id: Move(destination)
            for patrol_id, destination in destinations.items()
        }
        step(state, decisions)

    return state


def run_explicit_entry_game() -> GameState:
    """Follow fixed base orders on the explicit-entry star, using shortest paths."""
    return run_astar_game(explicit_entry_v1())


def run_astar_game(config: GameConfig) -> GameState:
    """Use A* for road decisions; base orders remain prescribed for P1-P4."""
    if config.automatic_base_entry:
        raise ValueError("This demo requires explicit base entry.")
    routes = {
        "P1": ("A", "B", "F"), "P2": ("A", "B", "F"),
        "P3": ("B", "A", "F"), "P4": ("B", "A", "F"),
    }
    bases = {base.base_id: base for base in config.bases}
    if not set(config.patrol_ids).issubset(routes) or not {"A", "B", "F"}.issubset(bases):
        raise ValueError("The prescribed demo requires patrol IDs P1-P4 and bases A, B, F.")
    if config.final_base_id != "F":
        raise ValueError("The prescribed demo's final base must be F.")

    def prescribed_base(state: GameState, patrol_id: str) -> BaseConfig:
        completed = state.patrols[patrol_id].completed_bases
        target = next(base_id for base_id in routes[patrol_id] if base_id not in completed)
        return bases[target]

    return run_game(config, prescribed_base)


def _format_time(value: int | float | None) -> str:
    return "--" if value is None else f"{value:g}"


def print_report(report: GameReport) -> None:
    """Present calculated results; all game logic remains in the simulator."""
    print("Riepilogo della partita:")
    print(f"Stato: {report.status.value}")
    print(f"Chiusura al minuto: {report.ended_at}")
    print(f"Pattuglie concluse: {report.completed_patrols}/{report.total_patrols} "
          f"({report.completion_fraction:.1%})")
    incomplete = report.total_patrols - report.completed_patrols
    print(f"Pattuglie non concluse: {incomplete}/{report.total_patrols} "
          f"({1 - report.completion_fraction:.1%})")
    print(f"Attesa totale in coda: {report.total_queue_wait_time} minuti")
    print(f"Attesa media in coda (tutte): {_format_time(report.mean_queue_wait_time)} minuti")
    print("Tempo medio di completamento (sole concluse): "
          f"{_format_time(report.mean_finish_time)} minuti")
    print("Ultimo completamento (se tutte concluse): "
          f"{_format_time(report.last_finish_time)}")
    print("Divario massimo (se tutte concluse): "
          f"{_format_time(report.finish_time_gap)} minuti")

    print("\nTempi per pattuglia (minuti):")
    print(f"{'Pattuglia':<10} {'Viaggio':>8} {'Coda':>6} {'Servizio':>9} "
          f"{'Attesa volontaria':>18} {'Fine':>6}")
    for metrics in report.patrols:
        print(f"{metrics.patrol_id:<10} {metrics.travel_time:>8} "
              f"{metrics.queue_wait_time:>6} {metrics.service_time:>9} "
              f"{metrics.voluntary_wait_time:>18} {_format_time(metrics.finish_time):>6}")

    print(f"\nOccupazione delle basi su {report.ended_at} minuti di partita:")
    print(f"{'Base':<6} {'Minuti occupati':>16} {'Occupazione':>13}")
    for metrics in report.bases:
        utilization = f"{metrics.utilization:.1%}" if metrics.utilization is not None else "--"
        print(f"{metrics.base_id:<6} {metrics.busy_time:>16} {utilization:>13}")


def print_search(result: SearchResult) -> None:
    root = result.root
    choice = result.destination.base_id if result.destination is not None else "attesa"
    visits = ", ".join(f"{action or 'attesa'}={child.visits}" for action, child in
                       sorted(root.children.items(), key=lambda item: item[0] or ""))
    print(f"[{root.run.game.time:02d}] {root.patrol_id} sceglie {choice}. "
          f"Visite {visits}. Turni simulati {result.simulated_steps}. "
          f"Tempo di ricerca {result.elapsed_seconds * 1000:.2f} ms.")


def main() -> None:
    parser = ArgumentParser(description="Esegue una partita scout e mostra il resoconto.")
    parser.add_argument(
        "--scenario", choices=("deterministic_v1", "explicit_entry_v1", "grid_v1", "passi_v1"),
        default="deterministic_v1", help="Scenario da eseguire (default: deterministic_v1).",
    )
    parser.add_argument("--policy", choices=("prescribed", "nearest", "greedy", "random", "queue", "mcts"),
                        default="prescribed", help="Criterio per scegliere la prossima base.")
    parser.add_argument("--seed", type=int, help="Seme di random o MCTS (predefinito 0).")
    parser.add_argument("--iterations", type=int, help="Iterazioni MCTS per decisione (predefinito 100).")
    arguments = parser.parse_args()
    if arguments.seed is not None and arguments.policy not in ("random", "mcts"):
        parser.error("--seed richiede --policy random o mcts.")
    if arguments.iterations is not None and (arguments.policy != "mcts" or arguments.iterations < 1):
        parser.error("--iterations richiede --policy mcts e un intero positivo.")
    seed = arguments.seed if arguments.seed is not None else 0
    if arguments.scenario == "deterministic_v1":
        if arguments.policy != "prescribed":
            parser.error("La politica scelta richiede uno scenario a ingresso esplicito.")
        final_state = run_prescribed_game()
    else:
        explicit_scenarios = {"explicit_entry_v1": explicit_entry_v1, "grid_v1": grid_v1,
                              "passi_v1": passi_v1}
        config = explicit_scenarios[arguments.scenario]()
        if arguments.policy == "prescribed":
            final_state = run_astar_game(config)
        elif arguments.policy == "mcts":
            budget = arguments.iterations or DEFAULT_ITERATIONS
            print(f"MCTS con {budget} iterazioni per decisione e seme {seed}.")
            final_state = run_mcts_game(config, iterations=budget, seed=seed, on_decision=print_search)
        elif arguments.policy == "random":
            final_state = run_game(config, make_random_selector(seed))
        elif arguments.policy == "queue":
            final_state = run_game(config, choose_queue_aware_base, reconsider=choose_queue_aware_base)
        else:
            selector = choose_nearest_base if arguments.policy == "nearest" else choose_greedy_base
            final_state = run_game(config, selector)

    print(f"Scenario: {final_state.config.scenario_id}")
    if arguments.policy == "random":
        print(f"Seme: {seed}")
    if not final_state.config.automatic_base_entry:
        print(f"Politica {arguments.policy}, percorsi minimi calcolati con A*.")
    print("Cronologia della partita:")
    for event in final_state.events:
        print(format_event(event))
    print()

    print_report(evaluate_game(final_state))


if __name__ == "__main__":
    main()
