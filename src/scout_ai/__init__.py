def main() -> None:
    from scout_ai.domain import create_initial_state
    from scout_ai.scenarios import deterministic_v1

    state = create_initial_state(deterministic_v1())
    print(f"Scout AI - scenario {state.config.scenario_id}")
    print(f"Tempo: {state.time}; scadenza: {state.config.deadline} minuti")
    for patrol in state.patrols.values():
        inventory = ", ".join(sorted(patrol.inventory)) or "vuoto"
        print(
            f"{patrol.patrol_id}: posizione={patrol.location}, "
            f"stato={patrol.mode.value}, inventario={inventory}, "
            f"prove completate={len(patrol.completed_bases)}"
        )
    for base in state.bases.values():
        occupant = base.occupant or "nessuno"
        queue = ", ".join(base.queue) or "vuota"
        print(f"Base {base.base_id}: occupante={occupant}, coda={queue}")
    print("Stato iniziale creato.")
