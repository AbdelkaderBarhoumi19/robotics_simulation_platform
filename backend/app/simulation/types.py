from dataclasses import dataclass, field
from typing import List, Literal, Dict, Any


@dataclass
class RobotState:
    x: float = 0.0
    y: float = 0.0
    theta: float = 0.0
    vx: float = 0.0
    omega: float = 0.0
    battery: float = 1.0
    status: Literal["idle", "moving", "charging", "error"] = "idle"
    front_distance: float = 1.0


@dataclass
class Obstacle:
    x: float
    y: float
    radius: float = 0.2


@dataclass
class Environment:
    width: float = 5.0
    height: float = 5.0
    obstacles: List[Obstacle] = field(
        default_factory=lambda: [
            Obstacle(x=1.5, y=0.0),
            Obstacle(x=0.0, y=1.5),
        ]
    )


@dataclass
class SimulationConfig:
    dt: float = 0.05
    env: Environment = field(default_factory=Environment)


@dataclass
class StateTransition:
    from_state: str
    to_state: str
    condition: str


@dataclass
class RobotProgramIR:
    initial_state: str
    states: List[str]
    transitions: List[StateTransition]
    commands: Dict[str, Dict[str, Any]]

