# Bench simulations

Two low-risk rehearsals of the control electronics, built on one full-size breadboard with the ESP32 off the board on female-to-male jumpers. They use different holes, so both can stay wired at once.

| Folder | What it rehearses | Voltage on the bench |
|---|---|---|
| `optical_gate_sim/` | Fire, cut-off on the IR beam break, timeout, chronograph | 3.3 V only |
| `bank_divider_sim/` | The 470 kΩ / 10 kΩ divider into D34: calibration and the 500-sample capture | up to 120 V from the bench supply, no capacitors |

Pins match the gun: D27 cut-off gate, D26 second gate, D18 trigger, D25 arm button, D34 bank voltage, D21/D22 OLED.

`./build.sh` regenerates the drawings. `make_layouts.py` checks the hole-by-hole layout against the schematic first (no shorts, every net connected, no hole used twice, nothing beside the high-voltage row) and refuses to draw if the check fails.

The sketches have not been compiled here: this environment has no Arduino toolchain. Expect to fix a typo or two on first upload.
