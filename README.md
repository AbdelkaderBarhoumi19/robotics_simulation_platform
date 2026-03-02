## Robotics Code Analysis and 3D Simulation Platform

This repository implements the technical assessment described in **“Robotics Code Analysis and 3D Simulation Platform”**.  
It is a small but complete web application that:

- Uploads and analyzes simplified **robot control code** (Python, C++‑ready).
- Extracts a **ROS‑like state machine** (states, transitions, robot commands).
- Runs a **real‑time simulation** of a mobile robot in a 3D scene.
- Lets the user control and observe the simulation from a browser UI.

---

### 1. High‑Level Architecture

- **Backend – Python / FastAPI**
  - `POST /api/upload` – accepts one or more robot code files (`.py`, `.cpp`).
  - Lightweight parser for Python that scans for a tiny DSL:
    - `STATE(Name)`
    - `TRANSITION(From, To, "condition")`
    - `CMD(State, vx=..., omega=..., status="...")`
  - Builds a `RobotProgramIR` object (initial state, list of states, transitions, per‑state commands).
  - Simulation engine:
    - Robot state: \(x, y, \theta, v_x, \omega\), battery, status, front‑distance sensor.
    - Simple environment with static obstacles.
    - Discrete‑time integration loop that:
      - Updates pose from velocity commands.
      - Computes front‑distance using a basic ray‑like check against obstacles.
      - Applies the state machine transitions (e.g. `front_obstacle`, `battery_low`).
  - `WebSocket /ws/sim` – receives control messages (`start`, `pause`, `resume`, `reset`, `speed`, `tick`) and returns simulation snapshots to the browser.

- **Frontend – HTML / JavaScript / Three.js**
  - Served statically from the backend root (`/`).
  - **Upload panel**:
    - File input to choose one or more robot code files.
    - “Analyze code” button that POSTs to `/api/upload`.
  - **Code analysis view**:
    - Shows the extracted state machine: initial state, states, transitions, and commands.
  - **Control panel**:
    - Start / Pause / Resume / Reset.
    - Simulation speed selector (0.5x, 1x, 2x).
  - **3D simulation view**:
    - Top‑down Three.js scene: light floor, grid, simple obstacles, and a cylindrical robot with a heading arrow and a sensor beam.
    - WebSocket client keeps sending `"tick"` messages while running and updates the scene using the snapshots from the backend.

---

### 2. Simulation Logic (What Is Being Simulated?)

Current demo focuses on a **differential‑drive mobile robot**:

- **Robot model**
  - Pose: \((x, y, \theta)\) in a flat 2D plane.
  - Commands: linear velocity `vx` and angular velocity `omega` taken from the current state’s `CMD(...)`.
  - Battery: simple scalar that drains slowly over time (used by potential future transitions).
  - Front sensor:
    - For each obstacle, compute the distance along the robot’s heading and take the minimum within a narrow field‑of‑view.
    - Exposed to the user as `front_distance` in meters.

- **State machine / example program**
  - The default program in `example_robot.py`:

    ```python
    STATE(Forward)
    STATE(Stop)

    TRANSITION(Forward, Stop, "front_obstacle")

    CMD(Forward, vx=0.4, omega=0.0, status="moving")
    CMD(Stop,    vx=0.0, omega=0.0, status="idle")
    ```

  - Behavior:
    - From the **Forward** state, the robot drives straight right from the center of the map.
    - When the front sensor reports an obstacle closer than a threshold, the transition
      `front_obstacle` triggers and the state changes to **Stop**.
    - In **Stop**, all velocities are zero and the robot remains still.

- **Main loop**
  - For each simulation step (controlled by `dt` and speed factor):
    1. Integrate pose with a very simple kinematic update
       (\(x, y, \theta\) from current `vx`, `omega`).
    2. Recompute `front_distance` using obstacle positions.
    3. Apply all transitions whose `from_state` matches the current state and whose
       condition is satisfied (`front_obstacle`, `battery_low`, etc.).
  - The frontend drives the simulation by sending a small `"tick"` message at a
    fixed period; each reply includes a snapshot:
    - Robot pose and velocities.
    - Sensor readings and status.
    - Current logical state.
    - Environment geometry.

---

### 3. Project Structure

```text
robosimai/
  README.md
  technical_overview.txt        # Longer textual design / plan
  example_robot.py              # Sample DSL program used in the demo

  backend/
    requirements.txt
    app/
      __init__.py
      main.py                   # FastAPI app, REST + WebSocket endpoints
      parsers/
        __init__.py
        python_parser.py        # Extracts RobotProgramIR from Python DSL
      simulation/
        __init__.py
        types.py                # RobotState, Environment, IR definitions
        engine.py               # SimulationEngine (physics + state machine)
    static/
      index.html                # Single-page UI + Three.js scene
```

The design keeps **parsing**, **simulation**, and **transport/UI** clearly separated,
so it is straightforward to:

- Add a C++ parser alongside `python_parser.py`.
- Swap the robot model (e.g. 4‑DOF arm) while keeping the same IR and UI.
- Replace the physics kernel with a more advanced engine if needed.

---

### 4. How to Run

#### Backend setup (Ubuntu / macOS / WSL)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run the FastAPI app with auto-reload
python -m uvicorn app.main:app --reload
```

By default the app listens on `http://127.0.0.1:8000/`.

#### Frontend (browser)

1. Open your browser at `http://localhost:8000`.
2. In **Upload robot code**:
   - Click **Choose Files** and select `example_robot.py`  
     (or your own file using the same DSL).
   - Click **Analyze code**.
3. Verify the **Code analysis (state machine)** panel:
   - Initial state, list of states.
   - Transitions (e.g. `Forward → Stop [front_obstacle]`).
   - Commands per state.
4. In **Controls**:
   - Click **Start** – the robot appears at the center of the grid and starts
     moving forward.
   - Watch the HUD (`Pose`, `Status`, `Front distance`, `Current state`) and the
     3D view as the robot approaches the right‑hand obstacle and stops.
   - Use **Pause / Resume / Reset** and change the speed as needed.

---

### 5. Extensibility Notes

This implementation intentionally focuses on **logical correctness and clarity**
rather than advanced physics. It is designed to be extended in several ways:

- **More complex code analysis**
  - Map real ROS‑like publish/subscribe patterns or message types onto the IR.
  - Support additional conditions and events (multiple sensors, timeouts, goals).

- **Richer simulation**
  - Multiple robots or agents in the same environment.
  - Additional states such as `Charging`, `Error`, `NavigateTo(target)`, etc.

- **Alternative robot models**
  - Replace the mobile base with a simple articulated arm by changing
    `RobotState` and the kinematic update in `SimulationEngine`.

These ideas are outlined in more detail in `technical_overview.txt`.

