from dataclasses import replace

from scout_ai.domain import BaseConfig, Edge, GameConfig, NodePosition
from scout_ai.heuristics import manhattan_heuristic, manhattan_minutes


def deterministic_v1() -> GameConfig:
    """Describe the fixed scenario in SPEC.md; each edge is bidirectional."""
    return GameConfig(
        scenario_id="deterministic_v1",
        nodes=("S", "A", "B", "F"),
        edges=(Edge("S", "A", 1), Edge("S", "B", 1), Edge("S", "F", 1)),
        bases=(
            BaseConfig(
                base_id="A",
                node_id="A",
                duration=2,
                capacity=1,
                reward_items=frozenset({"token"}),
            ),
            BaseConfig(
                base_id="B",
                node_id="B",
                duration=3,
                capacity=1,
                reward_items=frozenset({"map"}),
            ),
            BaseConfig(
                base_id="F",
                node_id="F",
                duration=2,
                capacity=1,
                prerequisites=frozenset({"A", "B"}),
                required_items=frozenset({"token", "map"}),
                consumed_items=frozenset({"token"}),
            ),
        ),
        patrol_ids=("P1", "P2", "P3", "P4"),
        start_node="S",
        deadline=20,
        automatic_base_entry=True,
        final_base_id="F",
    )


def explicit_entry_v1() -> GameConfig:
    """A small star to verify explicit entry, before designing the grid map."""
    original = deterministic_v1()
    locations = {"A": "N1", "B": "N2", "F": "N3"}
    return replace(
        original,
        scenario_id="explicit_entry_v1",
        nodes=("S", "N1", "N2", "N3"),
        edges=(Edge("S", "N1", 1), Edge("S", "N2", 1), Edge("S", "N3", 1)),
        bases=tuple(replace(base, node_id=locations[base.base_id]) for base in original.bases),
        automatic_base_entry=False,
    )


def grid_v1() -> GameConfig:
    """Describe the nine-node weighted grid specified in SPEC_GRID.md."""
    original = explicit_entry_v1()
    positions = (
        NodePosition("N0", 0, 0), NodePosition("N1", 1, 0), NodePosition("N2", 2, 0),
        NodePosition("N3", 0, 1), NodePosition("N4", 1, 1), NodePosition("N5", 2, 1),
        NodePosition("N6", 0, 2), NodePosition("N7", 1, 2), NodePosition("N8", 2, 2),
    )
    locations = {"A": "N6", "B": "N2", "F": "N8"}
    return replace(
        original,
        scenario_id="grid_v1",
        nodes=tuple(position.node_id for position in positions),
        node_positions=positions,
        edges=(
            Edge("N0", "N1", 1), Edge("N1", "N2", 1),
            Edge("N3", "N4", 1), Edge("N4", "N5", 4),
            Edge("N6", "N7", 2), Edge("N7", "N8", 2),
            Edge("N0", "N3", 1), Edge("N3", "N6", 1),
            Edge("N1", "N4", 1), Edge("N4", "N7", 1),
            Edge("N2", "N5", 1), Edge("N5", "N8", 1),
        ),
        bases=tuple(replace(base, node_id=locations[base.base_id]) for base in original.bases),
        start_node="N0",
    )


PASSI_V1_CANDIDATE_SITES = tuple(f"C{i}" for i in range(1, 10))
PASSI_WALKING_METRES_PER_MINUTE = 60


def passi_v1() -> GameConfig:
    """Walkable network traced from docs/maps/i-passi-bozza.png (BOOK §50)."""
    # Approximate metres, increasing east and south. Sites are placed on their path.
    coordinates = {
        "P": (0, 115), "C1": (143, 0), "C2": (190, 0), "C3": (267, 32),
        "C4": (166, 104), "C5": (76, 159), "C6": (288, 174),
        "C7": (40, 214), "C8": (149, 208), "C9": (262, 241),
        "north_west": (90, 0), "north_c4": (166, 0), "north_c3": (267, 0),
        "north_east": (308, 0), "east_tip": (308, -6),
        "porta_west": (90, 69), "porta_c4": (166, 69), "porta_verga": (234, 69),
        "porta_c3": (267, 69), "porta_east": (308, 69),
        "start_parish": (60, 115), "start_cuoco": (90, 115),
        "parish_north": (60, 147), "cuoco_parish": (90, 147), "parish_south": (60, 164),
        "sanctis_west": (90, 159), "sanctis_c8": (149, 159), "sanctis_c4": (166, 159),
        "sanctis_verga": (234, 159), "east_c6": (308, 174),
        "giordani_west": (0, 241), "giordani_cuoco": (90, 241),
        "giordani_c8": (149, 241),
    }
    positions = {name: NodePosition(name, x, y) for name, (x, y) in coordinates.items()}
    # Each pair of consecutive names is one bidirectional walkable segment.
    streets = (
        ("north_west", "C1", "north_c4", "C2", "north_c3", "north_east"),
        ("porta_west", "porta_c4", "porta_verga", "porta_c3", "porta_east"),
        ("P", "start_parish", "start_cuoco"),
        ("parish_north", "cuoco_parish"),
        ("parish_south", "C5", "sanctis_west", "sanctis_c8", "sanctis_c4",
         "sanctis_verga", "C6"),
        ("giordani_west", "giordani_cuoco", "giordani_c8", "C9"),
        ("P", "giordani_west"),
        ("start_parish", "parish_north", "parish_south", "C7"),
        ("north_west", "porta_west", "start_cuoco", "cuoco_parish", "sanctis_west",
         "giordani_cuoco"),
        ("north_c4", "porta_c4", "C4", "sanctis_c4"),
        ("north_c3", "C3", "porta_c3"),
        ("porta_verga", "sanctis_verga"),
        ("sanctis_c8", "C8", "giordani_c8"),
        ("east_tip", "north_east", "porta_east", "east_c6"),
    )
    edges = []
    for street in streets:
        for origin, destination in zip(street, street[1:]):
            # A bend without a junction stays inside one edge, including at C6 and C7.
            minutes = manhattan_minutes(positions[origin], positions[destination],
                                        PASSI_WALKING_METRES_PER_MINUTE)
            edges.append(Edge(origin, destination, minutes))

    # The reported two-minute walk has one junction. The bend at (308, 241)
    # lies inside the second edge. Positive whole minutes force a 1 + 1 split.
    edges.extend((Edge("C6", "east_c6", 1), Edge("east_c6", "C9", 1)))
    # The one-minute corner segment sets a conservative upper bound for A*
    # in schematic metres per minute, independent of the nominal walking speed.
    corner_metres = manhattan_heuristic(positions["east_c6"], positions["C9"])
    rules = explicit_entry_v1()
    locations = {"A": "C5", "B": "C8", "F": "C6"}
    return replace(
        rules, scenario_id="passi_v1", start_node="P", nodes=tuple(positions),
        node_positions=tuple(positions.values()), edges=tuple(edges),
        coordinate_units_per_minute=max(PASSI_WALKING_METRES_PER_MINUTE, corner_metres),
        bases=tuple(replace(base, node_id=locations[base.base_id]) for base in rules.bases),
    )
