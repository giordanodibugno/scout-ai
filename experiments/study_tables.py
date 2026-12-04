"""Regenerate the numerical tables in Italian from the study's archived games."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean

def score(row):
    return (-row["completed"], row["finish_total"], row["queue"])


def read(directory, filename):
    with (directory / filename).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def fmt(number):
    return f"{number:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    return "\n".join(lines)


def group(rows, *keys):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    return groups


def tables(directory):
    games = read(directory, "policy_games.jsonl")
    summaries = read(directory, "policy_summary.jsonl")
    orders = read(directory, "orders.jsonl")
    searches = read(directory, "searches.jsonl")
    layouts = read(directory, "layouts.jsonl")
    layout_orders = read(directory, "layout_orders.jsonl")
    assert len(games) == 2745 and len(summaries) == 27 and len(searches) == 300
    assert len(layouts) == 1512 and len(layout_orders) == 8064
    labels = {"nearest":"Vicina", "random":"Casuale", "mcts":"MCTS"}
    names = {"corridor_A":"Corridoio F presso A", "corridor_B":"Corridoio F presso B",
             "star":"Stella libera", "chain":"Stella vincolata", "grid":"Griglia",
             "passi_16":"Passi 16", "passi_20":"Passi 20", "passi_26":"Passi 26", "detour":"Passi 26 + D"}
    yield "# Tabelle dello studio comparativo"
    yield "## Strategie"
    yield ("Una riga per condizione e politica. Le medie sono per partita. Viaggio e coda sono "
           "minuti-pattuglia. Il corridoio ha una pattuglia, le altre istanze quattro. "
           "La distribuzione riporta completamenti × numero di partite. IC indica l'intervallo di "
           "Wilson al 95% per la percentuale di partite in cui termina l'intero gruppo.")
    policy_rows = []
    for r in summaries:
        ci = r["all_done_wilson"]
        success = fmt(100*r["all_done"]/r["games"]) + "%"
        if ci:
            success += f" [{fmt(100*max(0,ci[0]))}; {fmt(100*min(1,ci[1]))}]"
        policy_rows.append([names[r["condition"]], labels[r["policy"]], r["games"],
                            ", ".join(f"{k}×{v}" for k,v in r["hist"].items()),
                            fmt(r["completed"]), fmt(r["travel"]), fmt(r["queue"]), success, fmt(r["steps"])])
    yield table(["Istanza","Strategia","Partite","Distribuzione","Concluse","Viaggio","Coda",
                 "Tutte concluse (IC, %)","Turni MCTS"], policy_rows)
    yield "### Controllo esplorativo della prova facoltativa"
    detour = [r for r in games if r["condition"]=="detour"]
    yield table(["Strategia","Partite","Partite in cui inizia D","Servizi avviati in D"],
                [[labels[p],len(block),sum(r["optional_services"]>0 for r in block),
                  sum(r["optional_services"] for r in block)] for (p,),block in group(detour,"policy").items()])
    yield "## Controllo esatto della politica casuale"
    summary = {(r["condition"],r["policy"]):r for r in summaries}
    rows = []
    for (name,), block in group(orders,"condition").items():
        counts = Counter(r["completed"] for r in block)
        avg = mean(r["completed"] for r in block)
        rows.append([names[name], len(block), ", ".join(f"{k}×{counts[k]}" for k in sorted(counts)),
                     fmt(avg), fmt(summary[name,"random"]["completed"] - avg), fmt(mean(r["queue"] for r in block))])
    yield table(["Istanza","Assegnazioni","Distribuzione esatta","Concluse attese",
                 "Media 256 semi meno attesa","Coda attesa"], rows)
    star = [r for r in orders if r["condition"] == "star"]
    mechanisms = {"Moneta comune":[r for r in star if len(set(r["order"]))==1],
                  "Estrazioni individuali":star,
                  "Divisione 2+2":[r for r in star if r["order"].count("A")==2]}
    yield table(["Stella libera","Assegnazioni","Concluse attese","Coda attesa"], [
        [name,len(block),fmt(mean(r["completed"] for r in block)),fmt(mean(r["queue"] for r in block))]
        for name,block in mechanisms.items()])
    yield "## Collocazioni e trasferimento"
    winners = {}
    for (deadline,), block in group(layouts,"deadline").items():
        best = min(map(score,block))
        winners[deadline] = [r["layout"] for r in block if score(r)==best]
    rows = []
    for (deadline,), block in group(layouts,"deadline").items():
        counts = Counter(r["completed"] for r in block)
        opt = min(map(score,block))
        transferred = [r for r in block if r["layout"] in winners[20]]
        rows.append([deadline, ", ".join(f"{k}×{v}" for k,v in sorted(counts.items())),
                     f"{-opt[0]} / {opt[1]} / {opt[2]}", len(winners[deadline]),
                     f'{sum(score(r)==opt for r in transferred)}/{len(transferred)}'])
    yield table(["Scadenza","Distribuzione su 504 terne","Ottimo concluse / tempi / coda",
                 "Terne ottime","Ottime anche qui fra le ottime a 20"],rows)
    exact_scores = {}
    for (layout,), block in group(layout_orders,"layout").items():
        assert len({r["order"] for r in block}) == len(block) == 16
        exact_scores[layout] = tuple(mean(score(r)[i] for r in block) for i in range(3))
    best_random = min(exact_scores.values())
    random_winners = sorted(k for k,v in exact_scores.items() if v==best_random)
    greedy = {r["layout"]:score(r) for r in layouts if r["deadline"]==20}
    union = sorted(set(winners[20]) | set(random_winners) | {"C5-C8-C6"})
    yield "A 20 minuti ogni casella contiene concluse / somma tempi convenzionali / coda. L'asterisco indica l'ottimo di colonna."
    rows = []
    for layout in union:
        cells = []
        for data in (greedy,exact_scores):
            count,finish,queue = data[layout]
            cells.append(" / ".join(map(fmt,(-count,finish,queue))) + (" ★" if data[layout]==min(data.values()) else ""))
        rows.append([layout,*cells])
    yield table(["Disposizione A–B–F","Greedy","Casuale esatta"],rows)
    yield "## Ricerche a budget limitato"
    yield ("Ogni casella riporta successi entro le prime 19 valutazioni → successi a fine ricerca, "
           "sul numero di avvii. Un successo richiede parità con l'ottimo su tutti e tre i criteri. "
           "Il costo è il numero di disposizioni distinte effettivamente valutate.")
    rows = []
    for (deadline,start), block in group(searches,"deadline","start").items():
        cells = []
        for (method,), trials in group(block,"method").items():
            cells.append(f'{sum(r["hit19"] for r in trials)} → {sum(r["hit"] for r in trials)} / {len(trials)}')
        rows.append([deadline,start,*cells])
    yield table(["Scadenza","Partenza","Hill climbing","Ricerca casuale","Annealing"],rows)
    yield table(["Metodo","Avvii","Costo medio","Costo min–max","Successi a 19","Successi finali",
                 "Missioni perse in media rispetto al massimo"], [
        [method,len(block),fmt(mean(r["cost"] for r in block)),f'{min(r["cost"] for r in block)}–{max(r["cost"] for r in block)}',
         sum(r["hit19"] for r in block),sum(r["hit"] for r in block),fmt(mean(r["gap"] for r in block))]
        for (method,),block in group(searches,"method").items()])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, default=Path("results/studio_v1"), nargs="?")
    directory = parser.parse_args().directory
    content = "\n\n".join(tables(directory)) + "\n"
    (directory / "TABELLE.md").write_text(content, encoding="utf-8", newline="\n")
