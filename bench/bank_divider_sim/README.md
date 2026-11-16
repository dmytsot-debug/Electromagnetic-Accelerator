# Bank-voltage divider rehearsal (breadboard)

The 470 kΩ / 10 kΩ / 1 nF divider on the breadboard, fed by the bench supply with no capacitors connected. D34 sees the supply voltage divided by 48, so 120 V reads 2.50 V.

The perfboard build in [docs/divider-perfboard.md](../../docs/divider-perfboard.md) uses 8.2 kΩ in place of the 10 kΩ. That divides by 58.3 and puts the 126 V bank at 2.16 V, inside the range where the ESP32's ADC is accurate. To rehearse with 8.2 kΩ, change `DIVIDER_RATIO` in the sketch to `(470.0 + 8.2) / 8.2` and scale the expected column below by 48 / 58.3. The ohmmeter check in the safety list then reads about 8.1 kΩ.

This rehearsal has no run report yet.

Drawings: `schematic.png`, `breadboard_layout.png` (10 wires).

## Safety

Nothing stores energy, but 120 V DC is on one breadboard row and on the two supply clips.

- Row 12, left half, is the high-voltage row. Only the 470 kΩ and the supply + wire sit in it. Left rows 11 and 13 stay empty.
- Supply current limit at its lowest setting. The divider draws 0.25 mA at 120 V.
- Output off and knob at zero before any wire moves. Above 50 V the build guide's rules apply: glasses, one hand, a second person in the room.
- ESP32 on the power bank. The divider ties the ESP32's ground to the supply's −.
- Before any voltage: meter on ohms, hole 16e to the − rail must read about 9.8 kΩ. If the 10 kΩ is not seated, D34 sees the full supply through 470 kΩ.

## Part 1: calibration

Multimeter on the supply's terminals. Step upward and write down both readings.

| Supply (meter) | Expected at D34 | OLED pin mV | OLED volts | Meter ÷ OLED |
|---|---|---|---|---|
| 10 V | 0.21 V | | | |
| 20 V | 0.42 V | | | |
| 40 V | 0.83 V | | | |
| 80 V | 1.67 V | | | |
| 120 V | 2.50 V | | | |

Average the last column over 40, 80 and 120 V and put it in `CAL` at the top of the sketch. Re-upload and repeat the table: every row from 20 V up should be within 2 %.

Expect the 10 V row to read low or noisy. The ESP32's ADC is poor below about 0.15 V at the pin, which is 7 V of bank. That is a limit of the chip, and it means the ESP32 cannot tell you the bank is safe to touch. The multimeter does that.

## Part 2: capture rehearsal

The gun logs the discharge by starting 500 timestamped samples when the bank falls 5 %. Here:

1. Set 40 V and wait for `capture armed`.
2. Switch the supply's output off (or turn the knob down quickly).
3. The OLED shows `CAPTURE 1` with the first and last voltage and the time per point. The 500 samples are printed on serial as CSV.

To read the CSV, plug the ESP32 into the laptop only with the supply's output off and its clips removed from the board.

The reference only moves up, so stepping the voltage down by more than 5 % also triggers a capture. Step upward during Part 1.

For the gun, set `SAMPLE_INTERVAL_US` to 0 and note the `us per point` figure the OLED reports: that is the fastest this ADC call samples, and it decides how many points land inside the 5.5 ms pulse.
