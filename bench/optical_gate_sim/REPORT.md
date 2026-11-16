# Optical gate simulation: run report

Report written 2026-11-16. The bench run took place between 2026-11-14 and 2026-11-16.

**Result:** the cut-off firmware worked on the real IR gate parts. Each press of the arm button turned the trigger LED on, and the LED went off when the card broke gate 1 (OLED: `CUT`). With no card, the LED went off on its own after the timeout (OLED: `TIMEOUT`). No timing numbers were recorded, so this run confirms the logic, not the speed of the gate.

## What was built

A 3.3 V rehearsal of the stage-one cut-off on a full-size 830-point breadboard, using the parts bought for the gun's optical gate. Wiring followed `breadboard_layout.png` and `schematic.png` in this folder. The firmware is `optical_gate_sim.ino`, unchanged.

| On the gun | In the sim |
|---|---|
| IGBT gate driver input | Green LED on D18 behind 220 Ω |
| Arm command | Push button from D25 to GND (internal pull-up) |
| Cut-off gate past the coil's exit flange | Gate 1: 940 nm IR LED and phototransistor, signal on D27 |
| Chronograph gate | Gate 2, same parts, signal on D26, 39 rows (99.06 mm) after gate 1 |
| Slug | 30 mm card strip slid by hand down the centre channel |
| 12 ms timeout | 3 s timeout, because a hand is slow |

Each gate: IR LED from 3.3 V through 220 Ω, phototransistor from the signal pin to GND with a 10 kΩ pull-up to 3.3 V. Beam clear: phototransistor conducts, pin LOW. Beam blocked: pull-up wins, pin HIGH.

The ESP32 sat off the breadboard on 8 female-to-male jumpers, because the board only leaves one side of the ESP32's pins free when it is plugged in. The OLED (SSD1306, I2C on D21/D22) stood upright in column a.

### Change from the drawing

Both IR LEDs had 220 Ω resistors instead of the 150 Ω in the build guide, because only one 150 Ω was on hand. That gives about 9 mA per LED instead of 13 mA, which was enough across the 28 mm gap.

## Problem found and fixed

**Symptom.** After upload the idle screen stayed on "clear both gates" with both beams clear: the gates read `BLOCKED`. Covering a phototransistor with a finger made it read `clear`, and lifting the finger brought `BLOCKED` back.

**Cause.** The LEDs and phototransistors stood upright in the breadboard, so both domes pointed at the ceiling and the IR beam never crossed the channel. The finger reflected the LED's light down into the sensor, which is why covering it gave the opposite of the expected reading. That reversal also showed the sensor, its polarity and its wiring were fine.

**Fix.** Each IR LED and phototransistor was bent 90° just above the board so the domes face each other across the channel. Both gates then read `clear` with the beam open and `BLOCKED` when a finger or the card was in the beam. No wiring or resistor changes were needed.

**Lesson for the gun.** The beam of a 5 mm IR LED is narrow, about 20°. The printed gate housing on the barrel must hold the LED and phototransistor dome to dome on one axis, or the gate will read blocked with nothing in it.

## Tests run

| Test | What was done | Result |
|---|---|---|
| Cut-off at mixed speeds | Pressed the button, slid the card through gate 1 and gate 2 at different hand speeds | Pass: the LED went off when the card reached gate 1; OLED showed `CUT` |
| Timeout | Pressed the button and did not move the card | Pass: the LED went off by itself after 3 s; OLED showed `TIMEOUT` |

## Not tested in this run

- **Refuse to fire:** the button pressed with the card already in gate 1 (the sketch should do nothing).
- **Chronograph accuracy:** comparing `v` (gate-to-gate speed) with `v1` and `v2` (card length over blocked time).
- **`CUT_DELAY_US`** at 500 ms, and **`TIMEOUT_US`** at the gun's 12 ms.
- **Recorded numbers:** `lag` (beam break to trigger LOW) and the speeds were not written down or logged from serial.

## What this run does and does not show

It shows the firmware sequence is right: arm, trigger on, cut on beam break, timeout as a backstop. It also shows the IR parts work as a gate at 3.3 V with 220 Ω and a 10 kΩ pull-up, once aimed.

It does not show how fast the gate is. The ESP32's `lag` only starts once the pin changes. The phototransistor's own turn-off delay comes before that, and is likely 50 to 200 µs with a 10 kΩ pull-up. At the gun model's 17.8 m/s exit speed that is 1 to 3.5 mm of slug travel. Measuring it needs an oscilloscope on D27, or the cut-off delay tuning in build week 5.

## Known quirk

After a shot, the first button press only clears the results screen, and a second press fires the next shot. The OLED's "press for next shot" text is misleading. Fixing either the text or the sketch is still open.

## Next steps

1. Run the three untested checks above and log the serial CSV (`lag`, `v`, `v1`, `v2`) for 10 shots.
2. Move one pair onto the acrylic tube in the printed gate housing and confirm the beam passes through the acrylic.
3. Set `TIMEOUT_US` to 12000 before the sketch goes onto the gun.
