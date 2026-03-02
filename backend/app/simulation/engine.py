import math
import time
from typing import Dict, Optional

from .types import RobotState, SimulationConfig, RobotProgramIR


class SimulationEngine:
    def __init__(self) -> None:
        self._config = SimulationConfig()
        self._state = RobotState()
        self._program: Optional[RobotProgramIR] = None
        self._current_state_name: Optional[str] = None
        self._last_step_time: Optional[float] = None
        self._speed_factor: float = 1.0
        self._running: bool = False
        self._clients: Dict[int, bool] = {}

    def load_program(self, program: Optional[RobotProgramIR], config: SimulationConfig) -> None:
        self._program = program
        self._config = config
        self.reset()

    def register_client(self, client_id: int) -> None:
        self._clients[client_id] = True

    def unregister_client(self, client_id: int) -> None:
        self._clients.pop(client_id, None)

    def start(self, speed_factor: float = 1.0) -> None:
        self._speed_factor = speed_factor
        self._running = True
        self._last_step_time = time.time()

    def pause(self) -> None:
        self._running = False

    def resume(self) -> None:
        if not self._running:
            self._running = True
            self._last_step_time = time.time()

    def reset(self) -> None:
        self._state = RobotState()
        self._current_state_name = self._program.initial_state if self._program else "idle"
        self._running = False
        self._last_step_time = None

    def set_speed(self, factor: float) -> None:
        self._speed_factor = max(0.1, min(factor, 5.0))

    def _step_physics(self, dt: float) -> None:
        self._state.x += self._state.vx * math.cos(self._state.theta) * dt
        self._state.y += self._state.vx * math.sin(self._state.theta) * dt
        self._state.theta += self._state.omega * dt
        self._state.battery = max(0.0, self._state.battery - 0.001 * dt)

    def _update_sensors(self) -> None:
        env = self._config.env
        min_dist = 1.0
        for obs in env.obstacles:
            dx = obs.x - self._state.x
            dy = obs.y - self._state.y
            dist = math.hypot(dx, dy) - obs.radius
            angle_to_obs = math.atan2(dy, dx)
            rel_angle = (angle_to_obs - self._state.theta + math.pi) % (2 * math.pi) - math.pi
            if abs(rel_angle) < math.radians(30):
                if 0.0 < dist < min_dist:
                    min_dist = dist
        self._state.front_distance = min_dist

    def _apply_state_logic(self) -> None:
        if not self._program or not self._current_state_name:
            return

        commands = self._program.commands.get(self._current_state_name, {})
        self._state.vx = float(commands.get("vx", 0.0))
        self._state.omega = float(commands.get("omega", 0.0))
        self._state.status = commands.get("status", "idle")

        for tr in self._program.transitions:
            if tr.from_state != self._current_state_name:
                continue
            cond = tr.condition
            if cond == "front_obstacle":
                if self._state.front_distance < 0.5:
                    self._current_state_name = tr.to_state
                    break
            elif cond == "battery_low":
                if self._state.battery < 0.2:
                    self._current_state_name = tr.to_state
                    break

    def get_state_snapshot(self) -> Dict:
        now = time.time()
        if self._running and self._last_step_time is not None:
            elapsed = now - self._last_step_time
            sim_dt = self._config.dt * self._speed_factor
            while elapsed >= sim_dt:
                self._step_physics(sim_dt)
                self._update_sensors()
                self._apply_state_logic()
                elapsed -= sim_dt
                self._last_step_time += sim_dt

        return {
            "robot": {
                "x": self._state.x,
                "y": self._state.y,
                "theta": self._state.theta,
                "vx": self._state.vx,
                "omega": self._state.omega,
                "battery": self._state.battery,
                "status": self._state.status,
                "front_distance": self._state.front_distance,
            },
            "env": {
                "width": self._config.env.width,
                "height": self._config.env.height,
                "obstacles": [
                    {"x": o.x, "y": o.y, "radius": o.radius} for o in self._config.env.obstacles
                ],
            },
            "program": {
                "current_state": self._current_state_name,
            },
            "running": self._running,
            "speed_factor": self._speed_factor,
        }

