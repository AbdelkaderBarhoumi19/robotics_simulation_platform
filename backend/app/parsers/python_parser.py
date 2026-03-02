from __future__ import annotations

import re
from typing import List, Tuple

from ..simulation.types import RobotProgramIR, StateTransition


STATE_DEF_RE = re.compile(r"STATE\((?P<name>[A-Za-z_][A-Za-z0-9_]*)\)")
TRANSITION_RE = re.compile(
    r"TRANSITION\((?P<src>[A-Za-z_][A-Za-z0-9_]*),\s*(?P<dst>[A-Za-z_][A-Za-z0-9_]*),\s*\"(?P<cond>[^\"]+)\""
)
CMD_RE = re.compile(
    r"CMD\((?P<state>[A-Za-z_][A-Za-z0-9_]*),\s*vx=(?P<vx>-?\d+(\.\d+)?),\s*omega=(?P<omega>-?\d+(\.\d+)?),\s*status=\"(?P<status>[a-z]+)\""
)


def parse_python_robot_code(files: List[Tuple[str, str]]) -> RobotProgramIR:
    states: List[str] = []
    transitions: List[StateTransition] = []
    commands = {}

    for _, content in files:
        for m in STATE_DEF_RE.finditer(content):
            name = m.group("name")
            if name not in states:
                states.append(name)

        for m in TRANSITION_RE.finditer(content):
            transitions.append(
                StateTransition(
                    from_state=m.group("src"),
                    to_state=m.group("dst"),
                    condition=m.group("cond"),
                )
            )

        for m in CMD_RE.finditer(content):
            state = m.group("state")
            commands[state] = {
                "vx": float(m.group("vx")),
                "omega": float(m.group("omega")),
                "status": m.group("status"),
            }

    if not states:
        states = ["Idle"]

    initial_state = states[0]

    return RobotProgramIR(
        initial_state=initial_state,
        states=states,
        transitions=transitions,
        commands=commands,
    )

