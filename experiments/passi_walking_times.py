"""Generate the I Passi walking-time map from the measured route and street geometry."""

from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from xml.sax.saxutils import escape

from scout_ai.heuristics import manhattan_heuristic
from scout_ai.pathfinding import astar_path
from scout_ai.scenarios import PASSI_V1_CANDIDATE_SITES, passi_v1


OUTPUT = Path(__file__).resolve().parents[1] / "docs" / "maps"
REFERENCE = ("C6", "east_c6", "C9")
MEASURED_SECONDS = 120


def road_points(start, end):
    """Trace the right-angle bends as drawn on the game map."""
    a, b = (start.x, start.y), (end.x, end.y)
    if a[0] == b[0] or a[1] == b[1]:
        return (a, b)
    vertical_first = end.node_id == "C7" or start.node_id == "east_c6"
    bend = (a[0], b[1]) if vertical_first else (b[0], a[1])
    return (a, bend, b)


def duration(seconds):
    minutes, remainder = divmod(round(seconds), 60)
    return f"{minutes}:{remainder:02d}"


def draw_map(config, positions, seconds_per_unit):
    scale = 4

    def project(point):
        return (42 + point[0] * scale, 72 + point[1] * scale)

    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1340 1090" role="img" aria-labelledby="title desc">',
             '<title id="title">Tempi di cammino stimati ai Passi</title>',
             '<desc id="desc">Secondi per arco. Il tratto C6–C9 cronometrato è evidenziato in blu.</desc>',
             '<style>text{font-family:Arial,sans-serif}.time{font-size:17px;font-weight:bold;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}.site{fill:white;font-size:15px;font-weight:bold}</style>',
             '<rect width="1340" height="1090" fill="white"/>']
    labels = []
    for edge in config.edges:
        a, b = positions[edge.origin], positions[edge.destination]
        points = [project(p) for p in road_points(a, b)]
        reference = (edge.origin, edge.destination) in zip(REFERENCE, REFERENCE[1:])
        color = "#16659a" if reference else "#69766c"
        coords = " ".join(f"{x},{y}" for x, y in points)
        value = round(manhattan_heuristic(a, b) * seconds_per_unit)
        lines.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="5"><title>{escape(edge.origin)} – {escape(edge.destination)}: {value} s</title></polyline>')
        # Put the label beside the longer leg if the street bends.
        start, end = max(zip(points, points[1:]), key=lambda pair:
                         abs(pair[0][0]-pair[1][0]) + abs(pair[0][1]-pair[1][1]))
        x, y = (start[0]+end[0])/2, (start[1]+end[1])/2
        horizontal = start[1] == end[1]
        x += 0 if horizontal else 8
        y += -8 if horizontal else 5
        anchor = "middle" if horizontal else "start"
        labels.append(f'<text class="time" x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}">{value}</text>')
    lines.extend(labels)
    for node, pos in positions.items():
        x, y = project((pos.x, pos.y))
        if node in (config.start_node, *PASSI_V1_CANDIDATE_SITES):
            color = "#a04723" if node == config.start_node else "#285641"
            lines.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{color}"/><text class="site" x="{x}" y="{y+5}" text-anchor="middle">{node}</text>')
        else:
            lines.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#38423c"><title>{escape(node)}</title></circle>')
    lines.append('<text x="42" y="28" font-size="21" font-weight="bold">I Passi · Secondi stimati per tratto</text>')
    lines.append('<text x="42" y="1070" font-size="18">In blu il percorso cronometrato C6–C9 (2 min). I tempi dei singoli archi sono stime nei due sensi.</text>')
    return "\n".join([*lines, "</svg>"]) + "\n"


def main():
    config = passi_v1()
    positions = {p.node_id: p for p in config.node_positions}
    lengths = {frozenset((e.origin, e.destination)):
               manhattan_heuristic(positions[e.origin], positions[e.destination]) for e in config.edges}
    reference_length = sum(lengths[frozenset(pair)] for pair in zip(REFERENCE, REFERENCE[1:]))
    seconds_per_unit = Fraction(MEASURED_SECONDS, reference_length)
    # A* only sees integer costs here: schematic lengths, with a consistent Manhattan bound.
    length_graph = replace(config, coordinate_units_per_minute=1, edges=tuple(
        replace(e, travel_time=lengths[frozenset((e.origin, e.destination))]) for e in config.edges))
    sites = (config.start_node, *PASSI_V1_CANDIDATE_SITES)
    distances = {(a, b): astar_path(length_graph, a, b).cost for a in sites for b in sites}
    assert len(lengths) == len(config.edges) == 43 and all(n > 0 for n in lengths.values())
    assert all(v == distances[b, a] for (a, b), v in distances.items())
    assert all(distances[a, b] <= distances[a, c] + distances[c, b] for a in sites for b in sites for c in sites)
    assert astar_path(length_graph, "C6", "C9").nodes == REFERENCE
    assert distances["C6", "C9"] * seconds_per_unit == MEASURED_SECONDS
    lines = [
        "# I Passi · Tempi di cammino", "",
        "![Mappa con la stima in secondi di ciascun arco](tempi-cammino.svg)", "",
        f"Il percorso misurato C6 → east_c6 → C9 vale {reference_length} metri schematici e {MEASURED_SECONDS} s. "
        f"Ogni stima vale lunghezza del percorso × {MEASURED_SECONDS}/{reference_length} secondi. "
        "Le lunghezze seguono le strade ortogonali e le loro svolte. Si assume la stessa andatura nei due sensi. "
        "Solo il totale di riferimento è cronometrato. Le distanze dello schema sono approssimate.", "",
        "## Tra partenza e siti candidati", "",
        "Minuti:secondi lungo il percorso stradale di lunghezza minima. "
        "Si arrotonda al secondo solo dopo aver sommato tutte le lunghezze. Prove e code sono escluse.", "",
        "| Da / a | " + " | ".join(sites) + " |", "| --- | " + " | ".join(["---:"] * len(sites)) + " |",
    ]
    for a in sites:
        lines.append("| " + a + " | " + " | ".join(duration(distances[a, b] * seconds_per_unit) for b in sites) + " |")
    lines.extend(["", "## Tutti i segmenti", "",
                  "L'ultima colonna mostra il peso attualmente usato nel simulatore e negli esperimenti. "
                  "Sommando valori già arrotondati si possono accumulare piccoli scarti rispetto al totale del percorso.", "",
                  "| Da | A | Lunghezza schematica (m) | Stima (s) | Simulatore v1 (min) |",
                  "| --- | --- | ---: | ---: | ---: |"])
    for e in config.edges:
        length = lengths[frozenset((e.origin, e.destination))]
        lines.append(f"| {e.origin} | {e.destination} | {length} | {round(length * seconds_per_unit)} | {e.travel_time} |")
    (OUTPUT / "tempi-cammino.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (OUTPUT / "tempi-cammino.svg").write_text(draw_map(config, positions, seconds_per_unit), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
