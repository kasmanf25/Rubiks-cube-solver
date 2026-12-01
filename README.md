# Rubik’s Cube Solver

A Python desktop tutor for a **3×3 cube**, built with PySide6 and the requested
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

## Enter your cube

- Hold white **U** on top, green **F** at front, red **R** on the right.
- Choose a palette color and click the corresponding stickers in the unfolded net.
- Centers are fixed: U white, R red, F green, D yellow, L orange, B blue.
- Every grid is viewed directly from outside its face, as an unfolded cube net.
  The top edge of F/R/L/B touches U. The bottom row of U and top row of D touch F.
  The top row of B touches the back edge (top row) of U.
- Each color must occur nine times. The app checks piece identities, edge flips,
  corner twists, and permutation parity before solving.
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

Solutions use a layer-based algorithm and are verified by applying them back to the
input cube. They are **not guaranteed shortest**. Internal slice/whole-cube rotations
are converted to standard face turns so you can keep a consistent orientation.

The earlier README describes future 2×2 and timer ideas; those are outside this 3×3 implementation.

## Tests

```sh
python -m pip install pytest
python -m pytest -q
```

Tests cover seeded random solves, notation inverses, impossible cube states,
3D turn geometry, color editing, and forward/backward UI playback.

## Dependencies and licensing

- PySide6 (Qt): https://doc.qt.io/qtforpython-6/ — LGPLv3/GPLv3/commercial licensing.
- rubik-cube: https://github.com/pglass/cube — MIT licensed.
- PyInstaller (build only): https://pyinstaller.org/ — GPL with a bootloader exception.

The original repository license is retained in `LICENSE`. Respect dependency license
terms when redistributing a packaged executable.
