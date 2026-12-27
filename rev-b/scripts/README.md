# Generator scripts

These scripts build the Rev B KiCad projects from one Python description per board, so the schematic and the PCB always share the same netlist.

| File | Purpose |
|---|---|
| `power.py`, `logic.py` (+ `logic_esp32.py`, `logic_bluepill.py`) | Circuits: parts, nets, PCB placement, hand-routed mains tracks, zones, DRC rules |
| `mklib.py` | Custom symbols and footprints in `../lib` (HLK-20M05, B0505S, ESP32-DevKitC-38, Blue Pill) |
| `kgen.py` | Schematic writer (every pin gets a net label) and PCB builder (pcbnew API) |
| `build.py` | Writes the schematic and project file (net classes, rules) |
| `pcb.py` | PCB stages: `place`, `dsn` (export for the autorouter), `import` (routes + zones + clean-up) |
| `route.sh` | Runs the stages with Freerouting 2.1.0 |
| `relink.py` | Regenerates a schematic and re-links footprints without re-routing |
| `drc.sh`, `render.sh` | DRC summary and SVG render |

## Requirements

- KiCad 9 with its Python module.
- Java 21 or newer, and `freerouting-2.1.0.jar`. Use 2.1.0: v2.6.0 shrinks track widths when it can't fit a route.

The scripts expect the repository's `rev-b` folder at `/work/rev-b` and the scripts at `/work/gen`. Change the paths at the top of `kgen.py` and in `route.sh` to match your machine.

```
python3 mklib.py
./route.sh power /work/rev-b/power 20
./route.sh logic_esp32 /work/rev-b/logic-esp32 20
./route.sh logic_bluepill /work/rev-b/logic-bluepill 20
```

The mains nets on the power board are routed by hand in `power.py` (`preroute_*`) and locked. The autorouter only routes the low-voltage nets.
