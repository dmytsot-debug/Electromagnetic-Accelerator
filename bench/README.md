# Bench rehearsals

Low-voltage breadboard builds of the control electronics, done before any full-voltage hardware exists. Each one stands in for part of the gun, which is why the folder names end in `_sim`. They are real circuits on a breadboard with an ESP32, not software simulations. The circuit and projectile model is in [`simulation/`](../simulation/README.md).

| Folder | What it rehearses | Voltage on the bench | State |
|---|---|---|---|
| `cap_charge_esp32/` | Charging front end: blocking diode, switch, charge resistor, bleeder. The capacitor bank is modelled in firmware | 3.3 V | Run on a breadboard; no data logged. [Report](../docs/stage1-2-bench-report.md) |
| `cutoff_timing_sim/` | Cut-off timing from two LED and photoresistor light gates | 3.3 V | Sketch and layout drawn; no run report yet |
| `optical_gate_sim/` | Fire, cut-off on the IR beam break, timeout, chronograph | 3.3 V | Run on a breadboard; logic confirmed, no timing data logged. [Report](optical_gate_sim/REPORT.md) |
| `bank_divider_sim/` | The 470 kΩ / 10 kΩ divider into D34: calibration and the 500-sample capture | up to 120 V from the bench supply, no capacitors | Sketch and layout drawn; no run report yet |

## Optical gate and bank divider

These two share one full-size breadboard, with the ESP32 off the board on female-to-male jumpers. They use different holes, so both can stay wired at once.

Pins match the gun: D27 cut-off gate, D26 second gate, D18 trigger, D25 arm button, D34 bank voltage, D21/D22 OLED.

`./build.sh` regenerates their drawings. It needs python3, and node with playwright for the PNGs. `make_layouts.py` checks the hole-by-hole layout against a netlist first (no shorts, every net connected, no hole used twice, nothing beside the high-voltage row) and refuses to draw if the check fails.

`optical_gate_sim.ino` ran unchanged on the breadboard; see its report. `bank_divider_sim.ino` has no run report yet, so treat it as untested.
