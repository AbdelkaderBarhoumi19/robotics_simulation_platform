from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from typing import List

from .simulation.engine import SimulationEngine
from typing import Optional

from .simulation.types import SimulationConfig, RobotProgramIR, StateTransition
from .parsers.python_parser import parse_python_robot_code


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


app = FastAPI(title="Robot Simulation Platform (Python/C++)")

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


simulation_engine = SimulationEngine()


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    index_path = STATIC_DIR / "index.html"
    return index_path.read_text(encoding="utf-8")


def _ir_to_dict(ir: Optional[RobotProgramIR]) -> Optional[dict]:
    if ir is None:
        return None
    return {
        "initial_state": ir.initial_state,
        "states": list(ir.states),
        "transitions": [
            {
                "from_state": t.from_state,
                "to_state": t.to_state,
                "condition": t.condition,
            }
            for t in ir.transitions
        ],
        "commands": ir.commands,
    }


@app.post("/api/upload")
async def upload_files(files: List[UploadFile] = File(...)) -> dict:
    python_files = []
    cpp_files = []

    for f in files:
        suffix = Path(f.filename).suffix.lower()
        content = (await f.read()).decode("utf-8", errors="ignore")
        if suffix == ".py":
            python_files.append((f.filename, content))
        elif suffix in {".cpp", ".cc", ".cxx"}:
            cpp_files.append((f.filename, content))

    ir = None
    if python_files:
        ir = parse_python_robot_code(python_files)

    sim_config = SimulationConfig()
    simulation_engine.load_program(ir, sim_config)

    return {
        "status": "ok",
        "python_files": [name for name, _ in python_files],
        "cpp_files": [name for name, _ in cpp_files],
        "ir": _ir_to_dict(ir),
    }


@app.websocket("/ws/sim")
async def websocket_simulation(ws: WebSocket) -> None:
    await ws.accept()
    client_id = id(ws)
    simulation_engine.register_client(client_id)

    try:
        while True:
            try:
                msg = await ws.receive_json()
            except WebSocketDisconnect:
                break

            action = msg.get("action")
            if action == "start":
                speed = float(msg.get("speed", 1.0))
                simulation_engine.start(speed_factor=speed)
            elif action == "pause":
                simulation_engine.pause()
            elif action == "resume":
                simulation_engine.resume()
            elif action == "reset":
                simulation_engine.reset()
            elif action == "speed":
                speed = float(msg.get("speed", 1.0))
                simulation_engine.set_speed(speed)
            elif action == "tick":
                # Just advance simulation and send a snapshot.
                pass

            state_payload = simulation_engine.get_state_snapshot()
            await ws.send_json(state_payload)

    finally:
        simulation_engine.unregister_client(client_id)
        await ws.close()

