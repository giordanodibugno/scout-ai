from dataclasses import dataclass, field
from enum import StrEnum


@dataclass(frozen=True)
class NodePosition:
    """Integer grid coordinates; travel duration belongs to the edge."""

    node_id: str
    x: int
    y: int


@dataclass(frozen=True)
class Edge:
    """An undirected connection, stored once for both travel directions."""

    origin: str
    destination: str
    travel_time: int


@dataclass(frozen=True)
class BaseConfig:
    base_id: str
    node_id: str
    duration: int
    capacity: int
    prerequisites: frozenset[str] = frozenset()
    required_items: frozenset[str] = frozenset()
    consumed_items: frozenset[str] = frozenset()
    reward_items: frozenset[str] = frozenset()


@dataclass(frozen=True)
class GameConfig:
    """Fixed rules shared by games using the same scenario."""

    scenario_id: str
    nodes: tuple[str, ...]
    edges: tuple[Edge, ...]
    bases: tuple[BaseConfig, ...]
    patrol_ids: tuple[str, ...]
    start_node: str
    deadline: int
    automatic_base_entry: bool = True
    final_base_id: str = "F"
    node_positions: tuple[NodePosition, ...] = ()
    coordinate_units_per_minute: int = 1
    starting_items: frozenset[str] = frozenset()


class GameStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    TIMED_OUT = "timed_out"


class PatrolMode(StrEnum):
    IDLE = "idle"
    TRAVELING = "traveling"
    QUEUED = "queued"
    SERVING = "serving"
    COMPLETED = "completed"
    TIMED_OUT = "timed_out"


class EventKind(StrEnum):
    MOVE_STARTED = "move_started"
    ARRIVED = "arrived"
    QUEUE_ENTERED = "queue_entered"
    QUEUE_LEFT = "queue_left"
    WAIT_STARTED = "wait_started"
    SERVICE_STARTED = "service_started"
    SERVICE_COMPLETED = "service_completed"
    PATROL_COMPLETED = "patrol_completed"
    PATROL_TIMED_OUT = "patrol_timed_out"
    GAME_COMPLETED = "game_completed"
    GAME_TIMED_OUT = "game_timed_out"


@dataclass(frozen=True)
class GameEvent:
    """A recorded fact, not an action request or a scheduled future event.

    Journeys use origin/destination, waits use origin as the current node,
    and queue/service events use base_id. Game closure has no patrol_id.
    Unused fields remain None. The simulator supplies the appropriate fields.
    """

    time: int
    kind: EventKind
    patrol_id: str | None = None
    origin: str | None = None
    destination: str | None = None
    base_id: str | None = None


@dataclass(frozen=True)
class Travel:
    """A directed journey on an edge, ending at arrival_time."""

    origin: str
    destination: str
    arrival_time: int


@dataclass(frozen=True)
class Move:
    destination: str


@dataclass(frozen=True)
class EnterBase:
    """Request service at a base located at the patrol's current node."""

    base_id: str


@dataclass(frozen=True)
class Wait:
    """Stay at the current node until the next minute's decision."""


@dataclass(frozen=True)
class LeaveQueue:
    """Give up a queue position and act at the same instant."""

    base_id: str
    next_action: Move | Wait | EnterBase


@dataclass
class PatrolState:
    patrol_id: str
    location: str | Travel
    mode: PatrolMode = PatrolMode.IDLE
    inventory: set[str] = field(default_factory=set)
    completed_bases: set[str] = field(default_factory=set)
    next_decision_time: int = 0
    finish_time: int | None = None
    queue_arrival_time: int | None = None
    service_end_time: int | None = None
    mode_before_timeout: PatrolMode | None = None


@dataclass
class BaseState:
    base_id: str
    queue: list[str] = field(default_factory=list)
    occupant: str | None = None


@dataclass
class GameState:
    """A game's current data, independent of policies and presentation."""

    config: GameConfig
    time: int
    patrols: dict[str, PatrolState]
    bases: dict[str, BaseState]
    status: GameStatus = GameStatus.RUNNING
    ended_at: int | None = None
    events: list[GameEvent] = field(default_factory=list)


def create_initial_state(config: GameConfig) -> GameState:
    """Create independent mutable state for a known scenario configuration."""
    return GameState(
        config=config,
        time=0,
        patrols={
            patrol_id: PatrolState(patrol_id=patrol_id, location=config.start_node,
                                   inventory=set(config.starting_items))
            for patrol_id in config.patrol_ids
        },
        bases={base.base_id: BaseState(base_id=base.base_id) for base in config.bases},
    )
