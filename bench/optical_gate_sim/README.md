# Optical gate rehearsal (breadboard)

The real IR gate parts and the real firmware logic, at 3.3 V, with a card strip as the slug.

| Gun | Breadboard |
|---|---|
| IGBT gate driver input | Green LED on D18 |
| Arm command | Button on D25 |
| Cut-off gate past the coil's exit flange | Gate 1 on D27 |
| Chronograph gate | Gate 2 on D26, 39 rows (99.06 mm) after gate 1 |
| Slug | 30 mm card strip on its edge in the centre channel |
| 12 ms timeout | 3 s (`TIMEOUT_US`), because a hand is slow |

Drawings: `schematic.png`, `breadboard_layout.png` (22 wires, numbered, hole by hole).

## The 150 Ω question

You have one 150 Ω and two IR LEDs. Use 220 Ω on both: (3.3 − 1.3) V ÷ 220 Ω = 9 mA, against 13 mA with 150 Ω. Across a 2 to 3 cm gap that is plenty for a phototransistor with a 10 kΩ pull-up, and both gates then behave the same. Do not put the two IR LEDs in series on 3.3 V: two forward drops leave almost nothing for the resistor.

## Build order

1. Rails and the two bridges. Beep test: + to − silent, left + to right + beeps.
2. OLED and its four connections. Upload the sketch. The idle screen should appear.
3. Gate 1. The idle screen shows `gate 1: clear`. Put a finger in the beam: `BLOCKED`.
   - Stuck on `BLOCKED`: the phototransistor is backwards (short leg belongs in the signal row), or the pair is not facing each other. A phone camera shows a lit IR LED as a faint purple dot.
   - Stuck on `clear` with the beam covered: room light is reaching the sensor. Shade it or turn the board away from the window.
4. Gate 2, same check.
5. Trigger LED and button.

## Run it

Serial Monitor at 115200 prints one CSV line per shot.

1. Hold the card above gate 1. Press the button: the green LED turns on.
2. Slide the card down the channel through gate 1 and gate 2. The LED turns off the instant gate 1 breaks.
3. Read the OLED:
   - `on`: trigger-on time, button to cut.
   - `lag`: microseconds from the beam-break interrupt to the trigger pin going low.
   - `1-2` and `v`: time between the gates and speed.
   - `v1`, `v2`: speed from how long the card blocked each beam (card length ÷ blocked time). `-1` means that gate never saw the card.
4. Press the button again for the next shot.

## Tests worth recording

| Test | Do this | Pass |
|---|---|---|
| Cut-off | 10 shots at mixed hand speeds | LED off at gate 1 every time; `lag` under 50 µs every time |
| Timeout | Press the button, do nothing | LED off by itself after 3 s, result `TIMEOUT` |
| Refuses to fire | Hold the card in gate 1, press the button | Nothing happens |
| Chronograph | Steady passes | `v`, `v1`, `v2` agree within about 15 % (your hand is not constant speed) |
| Delay | Set `CUT_DELAY_US` to 500000, re-upload | LED stays on half a second after gate 1 |
| Gun timeout | Set `TIMEOUT_US` to 12000 | LED is a 12 ms flash, result `TIMEOUT` unless the card is already moving |

## What this does not test

`lag` is measured from the moment the ESP32 sees the edge. The phototransistor's own turn-off delay happens before that and is invisible here. With a 10 kΩ pull-up it is typically 50 to 200 µs, which at 17.8 m/s is 1 to 3.5 mm of slug travel. Seeing it takes an oscilloscope on D27, or the tuning shots in week 5. If it turns out to matter, a smaller pull-up (4.7 kΩ or 2.2 kΩ) speeds it up.

Moving the pairs onto the acrylic tube is the next step: same wiring, longer leads.
