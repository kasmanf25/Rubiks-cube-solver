# Rubik’s Cube Solver

A Python desktop tutor for **3×3 and 2×2 cubes**, built with PySide6 and the requested
`from rubik.cube import Cube` import from `rubik-cube`.

## Run from Python

Install Python **3.11–3.14** (64-bit recommended), then open a terminal in this folder:

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

On Linux/macOS, use `python3`, then `.venv/bin/python` instead of the Windows paths.

## Build a Windows EXE

1. Install Python from https://www.python.org/downloads/windows/ with the **Python launcher** enabled.
2. Download or clone this repository and extract the folder if needed.
3. Double-click **build.bat**. Internet access is needed to install dependencies.
4. Open **dist\RubiksCubeSolver.exe** when the build finishes.

The script creates a separate build environment and packages a standalone, windowed EXE
using PyInstaller. The generated EXE does not need Python installed on the target PC.
Run the BAT on **Windows**; PyInstaller does not cross-compile Windows programs from Linux.
The Windows build has not been executed in this Linux development environment.

## Menu

The app opens on a main menu with three entries: **Rubik’s Cube Solver**, **Timer**
and **Best times**. Every screen has a **← Menu** button to go back.

## Enter your cube

- Pick the **cube size** first: **3×3 (classic)** or **2×2 (pocket cube)**.
- Hold white **U** on top, green **F** at front, red **R** on the right.
- Choose a palette color and click the corresponding stickers in the unfolded net.
- On the 3×3, centers are fixed: U white, R red, F green, D yellow, L orange, B blue.
  The 2×2 has no centers — every sticker of every face is entered (4 per face).
- Every grid is viewed directly from outside its face, as an unfolded cube net.
  The top edge of F/R/L/B touches U. The bottom row of U and top row of D touch F.
  The top row of B touches the back edge (top row) of U.
- On the 3×3 each color must occur nine times; on the 2×2 four times. The app checks
  piece identities, edge flips, corner twists, and (for the 3×3) permutation parity
  before solving.
- **Random scramble** generates a legal practice cube. **Reset colors** restores solved colors.

## Follow the solution

- Click **Find solution**. Calculation runs in a worker thread.
- Drag the 3D cube to inspect any side. Orbiting changes only the camera.
- Use **Next**, **Previous**, **Play/Pause**, **Restart**, and the animation-speed slider.
- Switch the dropdown to **Text notation** to read/copy the complete move sequence.
  Playback controls work in either view.
- `U D L R F B` are up, down, left, right, front, back. A plain move is clockwise,
  `'` means counterclockwise, and `2` means a half turn, viewed directly at that face.
- Editing input colors clears the previous solution. The editor keeps the original
  input while the 3D view shows playback progress.

Solutions use the two-phase (Kociemba) algorithm and are verified by applying them
back to the input cube. Typical 3×3 solutions are around 20–26 moves and near-solved
cubes solve in a few moves — short, but **not guaranteed to be the absolute
shortest** (God's number is 20). The 2×2 uses an IDA* corner solver over the
8! · 3⁷ corner states; its God's number is 11 half-turn turns and solutions are
usually well under that. Only standard face turns are used, so your orientation
stays consistent. The search tables are precomputed and bundled in
`solver_data.bin` and `solver2_data.bin`; regenerate them with
`python gen_solver_data.py` and `python gen_solver2_data.py` after changing the
solvers.

## Timer

Hold **Space** for at least one second and release to start the clock; press **Space**
again to stop. A release before one second is cancelled. While you hold, a rectangle
inside the box grows until it fills the box, marking the one-second activation. After
stopping, a small window asks whether you solved the cube: answering **Solved!** saves
the time, answering **Not solved** discards it — failed solves never reach Best times.

## Best times

The **Best times** page lists every confirmed solve, sorted with the best first
(bold, blue). Confirmed times are saved to a small JSON file in your user config
directory and survive restarts; delete that file to start over.

## Tests

```sh
python -m pip install pytest
python -m pytest -q
```

Tests cover seeded random solves for both cube sizes, notation inverses,
impossible cube states, 3D turn geometry, color editing, size switching,
forward/backward UI playback, timer activation, and Best times saving.

## Dependencies and licensing

- PySide6 (Qt): https://doc.qt.io/qtforpython-6/ — LGPLv3/GPLv3/commercial licensing.
- rubik-cube: https://github.com/pglass/cube — MIT licensed.
- PyInstaller (build only): https://pyinstaller.org/ — GPL with a bootloader exception.

The cube solvers ship in-repo (`solver.py` + `solver_data.bin` for the 3×3,
`solver2.py` + `solver2_data.bin` for the 2×2), derived from the MIT-licensed
two-phase implementation at https://github.com/tamnd/algorithm — no extra runtime
dependency.

The original repository license is retained in `LICENSE`. Respect dependency license
terms when redistributing a packaged executable.
