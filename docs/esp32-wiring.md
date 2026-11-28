# ESP32 wiring (single stage)

![ESP32 wiring diagram](figures/esp32-wiring.png)

Source: [`figures/src/make_esp32_wiring.py`](figures/src/make_esp32_wiring.py). Before it draws, the script checks the wiring: every needed connection is there, nothing extra is joined, each ESP32 pin carries one wire, the pins match `coilgun_controller.ino`, no pin breaks the ESP32's pin rules, and no wires cross. Render with `python3 docs/figures/src/make_esp32_wiring.py --md && node docs/figures/src/render.js 2 docs/figures/esp32-wiring.png esp32-wiring.svg 1480 1110`.

**Board:** Elegoo ESP32 dev board, drawn as the common 30-pin layout (one side ends D13, GND, VIN; the other D15, GND, 3V3). Go by the printed pin labels.

**Boards the ESP32 talks to**
- **Divider perfboard (built):** only the 470 kΩ / 8.2 kΩ / 1 nF divider. TAP and GND go to the ESP32; bank + and bank − come from the bleeder.
- **Gate driver PCB (built, as designed):** J1 pin 1 = 5 V, pin 2 = GND, pin 3 = TRIG. R3 (10 kΩ, TRIG to GND) and R1 (150 Ω, to the HCPL-3120) are already on the board.
- **Optical-gate perfboard near the barrel:** both IR LEDs, both phototransistors, 2 × 150 Ω and 2 × 10 kΩ. It is also where 5 V and GND are split off to J1 and the firing box, because the ESP32 has only one 5 V pin and two GND pins.
- **Firing control box:** ARM key switch and FIRE button, both closing to GND, plus the FIRE button light driven by D23 through Q1 (2N2222, 1 kΩ base, 100 kΩ pull-down).

## Pins

| Pin | GPIO | Direction | Wire and destination | Level | Notes |
|---|---|---|---|---|---|
| D34 | GPIO34 | in (ADC) | W1 ← divider TAP | 0–2.16 V | Bank voltage. Bank V = pin V × 58.3. |
| D32 | GPIO32 | in, pull-up | W9 ← ARM key switch | 3.3 V / 0 V | Switch closes to GND (W13). |
| D33 | GPIO33 | in, pull-up | W10 ← FIRE button | 3.3 V / 0 V | Button closes to GND (W13). |
| D23 | GPIO23 | out | W14 → firing box, Q1 base resistor (1 kΩ) | 0 / 3.3 V | FIRE button light: off, fast blink, slow blink, double blink, solid. |
| D25 | GPIO25 | in | W8 ← gate perfboard, gate 2 signal | 0.2 V clear / 3.3 V blocked | Chronograph. |
| D26 | GPIO26 | out | W6 → gate driver J1 pin 3 (TRIG) | 0 / 3.3 V | HIGH = IGBTs on. |
| D27 | GPIO27 | in, interrupt | W7 ← gate perfboard, gate 1 signal | 0.2 V clear / 3.3 V blocked | Rising edge = cut-off. |
| GND (by VIN) | – | ground | W5 → gate perfboard GND in (then W12 → J1 pin 2, W13 → firing box) | 0 V = bank − |  |
| VIN | – | 5 V out | W4 → gate perfboard 5 V in (then W11 → J1 pin 1) | ≈ 5 V | From the battery bank via USB. |
| GND (by 3V3) | – | ground | W2 → divider GND | 0 V = bank − | Ties the ESP32 to bank −. |
| 3V3 | – | 3.3 V out | W3 → gate perfboard 3V3 in | 3.3 V | Only for the two 10 kΩ pull-ups. |
| USB | – | power in | 5 V battery bank | 5 V | No laptop while the divider is wired to the bank. |

## Wires

| Wire | From | To |
|---|---|---|
| W1 | ESP32 D34 | divider TAP |
| W2 | ESP32 GND (by 3V3) | divider GND |
| W3 | ESP32 3V3 | gate perfboard 3V3 in |
| W4 | ESP32 VIN | gate perfboard 5 V in |
| W5 | ESP32 GND (by VIN) | gate perfboard GND in |
| W6 | ESP32 D26 | gate driver J1 pin 3 TRIG |
| W7 | ESP32 D27 | gate perfboard gate 1 signal |
| W8 | ESP32 D25 | gate perfboard gate 2 signal |
| W9 | ESP32 D32 | firing box ARM switch |
| W10 | ESP32 D33 | firing box FIRE button |
| W11 | gate perfboard 5 V out | gate driver J1 pin 1  5V |
| W12 | gate perfboard GND out | gate driver J1 pin 2 GND |
| W13 | gate perfboard GND out | firing box GND |
| W14 | ESP32 D23 | firing box FIRE light (Q1 base resistor) |
| USB | 5 V battery bank | ESP32 USB port |

Every wire is 18 AWG. On the ESP32 and J1 pins each wire is soldered to one female header socket and heat-shrunk; on the perfboards it is soldered to the pad.

## Firmware review notes (2026-11-24)

Two independent reviews of `coilgun_controller.ino` against the 3D model, the gate driver PCB and the simulation. The pins, gate polarity (beam broken = HIGH, rising edge), divider ratio (× 58.32), TRIG HIGH = IGBTs on, direct register writes, ARM/FIRE interlock and compatibility with Arduino-ESP32 core 2.x and 3.x all check out. Items 1 to 5 and 7 are applied in [`firmware/coilgun_controller/coilgun_controller.ino`](../firmware/coilgun_controller/coilgun_controller.ino); item 6 needs the bench. The gate 2 blanking is worked out from `GATE_SPACING_M`, which must be set to the measured spacing on the barrel. Most important first:

1. **Scale the timeout with bank voltage instead of raising `V_MIN_FIRE`.** Simulated cut-off times: 35 V → 14.88 ms, 40 V → 12.75 ms, 45 V → 11.28 ms, 50 V → 10.21 ms, 126 V → 5.52 ms. A fixed 15 ms timeout was too short below about 40 V. The first fix (raising `V_MIN_FIRE` to 45 V) made the 40 V test silently refuse to fire. Now the timeout is 1.4 × the simulated cut-off at the measured voltage (17.9 ms at 40 V, 7.7 ms at 126 V, capped at 21 ms), `V_MIN_FIRE` is 35 V, and the FIRE light fast-blinks when the bank is out of range.
2. **Also check gate 1's level in the wait loop**, not only its rising edge, so the shot still cuts off if the edge is missed or arrives during the 300 µs blanking: `if (dt > BLANK_US && beamBrokenFast(PIN_CUTOFF)) { gateOff(); tCut = esp_timer_get_time(); cutDone = true; break; }`.
3. **Ignore gate 2 for 5 ms after the cut-off**, and print NA for speeds outside about 4 to 40 m/s. The turn-off spike can otherwise fake a gate-2 trip and an impossible speed.
4. **After a TIMEOUT, require the ARM key to be cycled** (`armSeenOff = false`), and require ARM to read off for about 50 ms before `armSeenOff` is set.
5. **In `setup()`, set the pin mode before writing to it:** `pinMode(PIN_GATE_OUT, OUTPUT); digitalWrite(PIN_GATE_OUT, LOW);`. This is harmless today because R3 holds TRIG low, but the current order does nothing on core 3.x.
6. **Calibrate `VBANK_CAL`** against the multimeter at about 100 V. The classic ESP32 ADC can be a few percent off, and `V_MAX_FIRE` = 127 V sits right at the bank's 126 V rating.
7. Small items: `DEBOUNCE_MS` is 25 but the 3D model says 30 ms; the comment on lines 8–9 still says to add a TRIG pull-down (R3 is already on the PCB).

If the ESP32 crashes mid-shot, TRIG stays high until it reboots. The bank then empties through the coil as in the simulated no-cut-off case (the slug is pulled back to about 7 m/s), which wastes the shot but does not overload the IGBTs. A hardware pulse limiter (for example a 555 one-shot ahead of J1) would cover it if the team wants that.
