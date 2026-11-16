# Coilgun Circuitry

Electronics design for a coilgun (electromagnetic accelerator): a capacitor bank discharges into a multilayer coil to pull a mild-steel slug down a non-magnetic barrel. The first prototype is single stage; multi-stage is the goal.

## Status

No full-voltage hardware exists yet and nothing has been charged. Every number in this README is calculated, not measured.

| Work | State | Where |
|---|---|---|
| Single-stage design calculations | Complete on paper (updated 2026-11-10) and reproduced by a script | [docs/theoretical-framework.md](docs/theoretical-framework.md), [simulation/](simulation/README.md) |
| Design review | Issues, evidence and decisions logged | [docs/design-review.md](docs/design-review.md) |
| Firing logic: arm, cut-off on beam break, timeout | Run at 3.3 V on a breadboard. Logic confirmed by eye; no timing data logged | [bench/optical_gate_sim/REPORT.md](bench/optical_gate_sim/REPORT.md) |
| Charging front end: blocking diode, switch, bleeder | Run at 3.3 V on a breadboard with the capacitor modelled in firmware; no data logged | [docs/stage1-2-bench-report.md](docs/stage1-2-bench-report.md) |
| Cut-off timing with light gates, bank-voltage divider | Sketches and breadboard layouts drawn; no run report yet | [bench/](bench/README.md) |
| Divider perfboard, printed holders | Drawn; no build record yet | [docs/divider-perfboard.md](docs/divider-perfboard.md), `docs/*-holder-sketch.png` |
| Capacitor bank, coil, switch, barrel | Not built. The barrel tube is ordered and the optical-gate parts are on hand | |
| KiCad schematic and PCB | Not started | `kicad/` |

## Design at a glance (calculated)

| | |
|---|---|
| Bank | 2 × 0.1 F, 63 V electrolytics in series: 0.05 F at 126 V, 397 J, 10 kΩ 1 W balancing resistor across each |
| Bleeder | 1 kΩ 25 W aluminium-housed across the bank: 15.9 W, 126 V to under 5 V in 2.7 min |
| Coil | 4 layers × 41 turns = 164 turns of 1.02 mm (18 AWG) enamelled copper, 45.6 mm long, 18.3 mm ID, 27.1 mm OD, 11.7 m of wire, on a printed PETG holder (1 mm wall) that slides over the tube |
| Coil electrical | L = 209 µH (Wheeler), R_coil = 0.244 Ω, R_total = 0.304 Ω (overdamped) |
| Projectile | 7/16 in (11.1 mm) mild steel rod, 45.6 mm long, 34.6 g |
| Barrel | clear acrylic, 12 mm bore, 16 mm OD, one piece; the coil holder slides over it |
| Switch | IGBT / MOSFET, ≥ 200 V, ≥ 600 A pulse, turned off by an optical gate at the coil exit |
| Flyback path | SMC MBR60200W Schottky (200 V, 600 A surge) in series with 0.20 Ω pulse-rated wirewound, across the coil; switch sees 154 V at turn-off |
| Peak current | ≈ 372 A at 2.27 ms |
| Field at coil centre | ≈ 1.50 T |
| Cut-off | ≈ 5.52 ms, 312 A, bank left at 90.6 V |
| Muzzle velocity | 18.7 m/s at cut-off, 17.8 m/s (5.5 J) at coil exit simulated; 15–16.5 m/s expected after eddy, friction and back-EMF losses. The team chose the heavier slug for more energy over the 20 m/s target |
| Efficiency | 2.8 % of energy drawn, 1.4 % of energy stored (at exit) |
| Coil heating | ≤ 5.5 °C per shot |

![System diagram](docs/figures/system-diagram.png)

## Model limits

- The circuit holds the coil inductance at its air-core value (209 µH). The slug raises it as it enters the coil. The `--back-emf` option couples the slug's motion into the circuit and lowers the exit velocity from 17.8 to 17.3 m/s.
- Eddy currents in the solid steel slug and barrel friction are not modelled. The 15–16.5 m/s figure allows 15–30 % of the kinetic energy for them, and that allowance is an assumption.
- The 0.060 Ω external resistance (capacitor ESR, switch, leads) is an estimate, not a datasheet value.
- No result has been checked against a measurement.

## Run the model

```bash
pip install -r simulation/requirements.txt
```

```bash
python3 simulation/coilgun_model.py
```

It needs only numpy and takes a few seconds. Options are listed in [simulation/README.md](simulation/README.md).

## Repository layout

- `docs/theoretical-framework.md` all formulas and values, with figures
- `docs/design-review.md` issues, decisions and numbers that changed from the earlier design
- `docs/stage1-2-bench-report.md` report on the charging front-end breadboard
- `docs/divider-perfboard.md` bank-voltage divider perfboard layout, build order and meter checks
- `docs/figures/` system diagram, coil winding and divider perfboard drawings (sources in `docs/figures/src/`)
- `docs/*-holder-sketch.png` dimensioned drawings of the printed barrel, capacitor and ESP32 holders
- `simulation/` circuit and projectile model that reproduces the hand calculations
- `bench/` low-voltage breadboard rehearsals of the control electronics: ESP32 sketches, schematics, hole-by-hole layouts and one run report
- `model3d/` interactive 3D model of the bench with shot playback; see [model3d/README.md](model3d/README.md)
- `kicad/` KiCad projects (schematics and PCB layouts), not started

## Next steps

1. Repeat the bench rehearsals with serial logging and photos, and run the two that have no report yet.
2. Simulate the discharge loop in KiCad / ngspice and compare against `coilgun_model.py`.
3. Design the low-voltage control board: microcontroller, IGBT gate driver, optical gate input.
4. Review with the team before ordering boards or charging anything.

## Safety

126 V DC is well above the roughly 50 V level usually treated as safe to touch, and the bank stores about 400 J. Do not charge anything without a bleeder across the bank, a discharge stick, a meter reading under 5 V before hands go near it, and an experienced person supervising.
