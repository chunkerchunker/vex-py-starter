# vex-py starter

A "hello world" Python program for the VEX V5 Brain running the
[vex-py](../vex-py) MicroPython firmware, set up for editor completion and type checking.

## Setup

```sh
./scripts/setup.sh    # once: MicroPython standard-library stubs -> typings/ (needs uv)
```

Open the folder in VS Code with the Python and Pylance extensions (recommended on open).
Completion, hover docs and type errors then work for `vex` and the rest of what the Brain offers.
From the command line: `uvx pyright`.

| Path                 | What                                                                    |
|----------------------|-------------------------------------------------------------------------|
| `main.py`            | the program                                                             |
| `stubs/vex.pyi`      | the `vex` module (C in the firmware; this stub is its API reference)    |
| `typings/`           | MicroPython's standard library (`time`, `machine`, ...), gitignored     |
| `pyrightconfig.json` | points Pylance / pyright at both; add new files or folders to `include` |

`stubs/` is copied from vex-py.

## Run

With the vex-py firmware running on the Brain, over USB (the Brain's *user* port, the second of
the two):

```sh
mpremote connect /dev/cu.usbmodemXXXX run main.py         # run once
mpremote connect /dev/cu.usbmodemXXXX fs cp main.py :/sd/main.py   # run at every start, from the SD card
```

(`uvx mpremote ...` if mpremote isn't installed.) Or use vex-py's browser console,
`web/index.html`.
