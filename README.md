# vex-py starter

A "hello world" Python program for the VEX V5 Brain running the
[vex-py](../vex-py) MicroPython firmware, set up for editor completion and type checking.

## Setup

Open the folder in VS Code, desktop or vscode.dev (this repo in the browser:
<https://vscode.dev/github/chunkerchunker/vex-py-starter>), and install the recommended extensions
when asked: Python, Pylance, the
[vex-py simulator](https://marketplace.visualstudio.com/items?itemName=moshidoshi.vex-py-sim) and
[vex-py Brain Link](https://marketplace.visualstudio.com/items?itemName=moshidoshi.vex-py-brain).
Nothing else to install: the editor stubs are committed.
Completion, hover docs and type errors then work for `vex` and the rest of what the Brain offers.
From the command line: `uvx pyright`.

| Path                 | What                                                                    |
|----------------------|-------------------------------------------------------------------------|
| `main.py`            | the program                                                             |
| `stubs/vex.pyi`      | the `vex` module (C in the firmware; this stub is its API reference)    |
| `typings/`           | MicroPython's standard library (`time`, `machine`, ...)                 |
| `robot.json`         | the simulator's robot: size, wheels, gearing, motor ports               |
| `examples/`          | more programs (`tank_drive.py`)                                         |
| `pyrightconfig.json` | points Pylance / pyright at both; add new files or folders to `include` |

`stubs/` is copied from vex-py.

## Run

With the vex-py firmware running on the Brain, from VS Code: the
[vex-py Brain Link](https://marketplace.visualstudio.com/items?itemName=moshidoshi.vex-py-brain)
extension (`moshidoshi.vex-py-brain`, recommended when you open the folder) reaches the Brain
over WiFi, through vex-py's ESP32 bridge on a smart port, or through vex-py's hostlink on a
computer with the Brain on USB. Desktop VS Code, or vscode.dev in Chrome or Edge.

1. **VEX: Connect to Brain…**: `192.168.4.1` on the bridge's own WiFi network, `vex-xxxxxx.local`
   on a network it joined, or `127.0.0.1:5680` for hostlink. On vscode.dev, choose *Allow* when
   Chrome asks whether vscode.dev may access devices on your local network.
2. **VEX: Run Current File on Brain** (or the run button in the editor title): uploads this
   project's changed `.py` files to the SD card, then runs the file. Output and the REPL are in
   the *VEX Brain* terminal; **VEX: Stop Brain Program** or Ctrl-C there stops it.
3. **VEX: Upload Project to Brain** copies the project to `/sd`, so `main.py` becomes
   `/sd/main.py`, which the Brain runs at every start.

Or over USB (the Brain's *user* port, the second of the two):

```sh
mpremote connect /dev/cu.usbmodemXXXX run main.py         # run once
mpremote connect /dev/cu.usbmodemXXXX fs cp main.py :/sd/main.py   # run at every start, from the SD card
```

(`uvx mpremote ...` if mpremote isn't installed.) Or use vex-py's browser console,
`web/index.html`.

## Simulate

No Brain needed: the [vex-py simulator](https://marketplace.visualstudio.com/items?itemName=moshidoshi.vex-py-sim)
extension (`moshidoshi.vex-py-sim`, recommended when you open the folder) runs a program against a
simulated Brain screen, controller and drivetrain, in desktop VS Code or vscode.dev.

1. Open a program: `examples/tank_drive.py` drives, `main.py` prints and draws.
2. Run **VEX: Simulate Current File** (command palette, or the run button in the editor title).
3. Click the simulator, then drive with the keyboard: W/S and I/K are the left and right sticks
   (A/D and J/L the sideways axes, Shift for half speed).

`robot.json` describes the simulated robot: size, wheels, gearing (`net_ratio`, wheel turns per
motor-core turn) and which motor ports drive which side. Edit it to match your robot; the editor
completes and checks it. Motors, the IMU and GPS are simulated; other devices raise
`NotImplementedError`.
