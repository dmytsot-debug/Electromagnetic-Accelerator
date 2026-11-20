# ESP32 wiring (single stage)

![ESP32 wiring diagram](figures/esp32-wiring.png)

Source: [`figures/src/make_esp32_wiring.py`](figures/src/make_esp32_wiring.py). The script holds the wiring as data and checks it before drawing: every connection in the design list is present, no two supply or signal nets are joined, the pull-ups sit on 3V3, the 126 V net reaches only the divider, each ESP32 pin carries one wire, and no GPIO is a strapping, flash or input-only pin used the wrong way. Render with `python3 docs/figures/src/make_esp32_wiring.py --md && node docs/figures/src/render.js 2 docs/figures/esp32-wiring.png esp32-wiring.svg 1760 1600`.

**Board assumed: DOIT ESP32 DEVKIT V1, 30 pins** (ESP32-WROOM-32, pins printed as D34, D27, VIN, 3V3), picked because the bench sims call the pins D27 and D34. If the team's board is a 38-pin DevKitC or another layout, the GPIO numbers stay the same but the pin positions in the drawing are wrong: go by the printed label.

Firmware is not written yet. GPIO numbers are the current suggestion except GPIO34.

## Pins

| Pin (silkscreen) | GPIO | Direction | Connects to | Voltage level | Notes |
|---|---|---|---|---|---|
| D34 | GPIO34 | in (ADC1) | W1 ← divider TAP (DIV-J2 pin 1) | 0–2.16 V (126 V bank) | Input-only pin, ADC1: works with Wi-Fi on. Bank V = pin V × 58.3. |
| D27 | GPIO27 | in (interrupt) | W9 ← gate 1 SIG (10 kΩ pull-up to 3V3 on the perfboard) | 0.2 V clear / 3.3 V blocked | Rising edge = beam broken = turn the IGBTs off. |
| D25 | GPIO25 | in | W10 ← gate 2 SIG (10 kΩ pull-up to 3V3) | 0.2 V clear / 3.3 V blocked | Chronograph. Clashes with the bench sim's arm button (see flags). |
| D26 | GPIO26 | out | W8 → gate driver J1 pin 3 TRIG | 0 / 3.3 V | HIGH = IGBTs on (confirm). Floats during boot: add a 10 kΩ pull-down. |
| VIN | – | power out | W4 → splice S1 → W5 perfboard 5 V (LED resistors), W6 J1 pin 1 | ≈ 4.7–5 V from USB | Only output 5 V while USB powers the board. Never feeds a GPIO. |
| 3V3 | – | power out | W3 → perfboard 3V3 (both 10 kΩ pull-ups) | 3.3 V | Pull-ups go here, never to 5 V. |
| GND (by VIN) | – | ground | W7 → gate driver J1 pin 2 | 0 V = bank − | Same net as the other GND pin. |
| GND (by 3V3) | – | ground | W2 → perfboard GND (DIV-J2 pin 2) → W20 → bank − | 0 V = bank − | This wire ties the ESP32 to the bank's negative. |
| micro-USB | – | power in | battery bank's USB cable | 5 V | Battery bank only; no laptop while the bank is connected. |

## Wires

Every wire is one conductor of split Southwire 18/2 lamp wire, so they are all gold. Use the ribbed conductor for GND returns and the smooth one for everything else, and tag both ends with the W number (masking-tape flag or marked heat shrink). On the ESP32 and J1 pins each wire is soldered to one female header socket and heat-shrunk.

| Wire | From | To | Conductor | Carries |
|---|---|---|---|---|
| W1 | ESP32 D34 · GPIO34 | perfboard TAP (DIV-J2 pin 1) | smooth | bank-voltage reading, 0–2.16 V |
| W2 | ESP32 GND (right row, by 3V3) | perfboard GND (DIV-J2 pin 2) | ribbed (−) | the ground tie to bank − |
| W3 | ESP32 3V3 | perfboard 3V3 in | smooth | feeds the two 10 kΩ pull-ups |
| W4 | ESP32 VIN | splice S1 (near the ESP32) | smooth | VIN pin to splice S1, about 5 cm |
| W5 | splice S1 (near the ESP32) | perfboard 5 V in | smooth | feeds the two 150 Ω LED resistors |
| W6 | splice S1 (near the ESP32) | gate driver J1 pin 1 (5 V) | smooth | gate driver logic supply |
| W7 | ESP32 GND (left row, by VIN) | gate driver J1 pin 2 (GND) | ribbed (−) | gate driver logic ground |
| W8 | ESP32 D26 · GPIO26 | gate driver J1 pin 3 (TRIG) | smooth | HIGH = IGBTs on (confirm on the gate driver) |
| W9 | ESP32 D27 · GPIO27 | perfboard gate 1 SIG | smooth | cut-off interrupt, rising edge |
| W10 | ESP32 D25 · GPIO25 | perfboard gate 2 SIG | smooth | chronograph input |
| W11 | perfboard 1: LED + (after 150 Ω) | gate 1 housing: LED anode (long leg) | smooth | gate 1: IR LED anode, ≈ 24 mA |
| W12 | perfboard 1: LED − (GND) | gate 1 housing: LED cathode | ribbed (−) | gate 1: IR LED cathode to GND |
| W13 | perfboard 1: SIG (10 kΩ to 3V3) | gate 1 housing: PT collector | smooth | gate 1: phototransistor collector |
| W14 | perfboard 1: PT E (GND) | gate 1 housing: PT emitter | ribbed (−) | gate 1: phototransistor emitter to GND |
| W15 | perfboard 2: LED + (after 150 Ω) | gate 2 housing: LED anode (long leg) | smooth | gate 2: IR LED anode, ≈ 24 mA |
| W16 | perfboard 2: LED − (GND) | gate 2 housing: LED cathode | ribbed (−) | gate 2: IR LED cathode to GND |
| W17 | perfboard 2: SIG (10 kΩ to 3V3) | gate 2 housing: PT collector | smooth | gate 2: phototransistor collector |
| W18 | perfboard 2: PT E (GND) | gate 2 housing: PT emitter | ribbed (−) | gate 2: phototransistor emitter to GND |
| W19 | bleeder + tab | perfboard bank + (DIV-J1 pin 1) | smooth + red tape | bank + from the bleeder tab (HV) |
| W20 | bleeder − tab | perfboard bank − (DIV-J1 pin 2) | ribbed (−) | bank − from the bleeder tab |
| USB | battery bank USB port | ESP32 micro-USB | the bank's own cable | 5 V power |

## Flags before wiring

1. **TRIG floats while the ESP32 boots, resets, is being flashed, or if W8's socket falls off.** A floating optocoupler input can pick up enough noise to turn the IGBTs on with the bank charged. Add a 10 kΩ resistor from TRIG to GND at J1 (on the gate driver PCB if it has room, otherwise between J1 pins 3 and 2). Unless someone has checked that the gate driver already has one, treat this as required.
2. **The pin map conflicts with the bench sims.** `simulation/bench_sims` says "pins match the gun" but uses GPIO18 = trigger, GPIO26 = gate 2, GPIO25 = arm button. This sheet uses GPIO26 = TRIG and GPIO25 = gate 2, as given. GPIO26 is an output on one map and an input on the other. Pick one map before anyone wires or flashes. Changing the drawing is one line per pin in the script.
3. **No Fire or arm input.** The connection list has no button, but the bench sim has an arm button (and an OLED on GPIO21/22). The gun needs at least a Fire button, ideally behind a separate arm switch. GPIO18, 19, 21, 22 and 23 are free and safe.
4. **The 3V3 and 5 V feeds to the gate resistors were missing.** The 3D model's ESP32 has five sockets (GND, GPIO34, GPIO26, GPIO27, GPIO25) and draws J1 as one wire. This sheet adds W3 (3V3 to the pull-ups), W5 (5 V to the LED resistors), and J1's 5 V and GND wires (W6, W7). VIN has to feed two wires; two 18 AWG wires will not fit one header socket, so W4 runs to a heat-shrunk splice S1 that splits into W5 and W6.
5. **"Resistors at the ESP32 end, on the divider perfboard" contradicts the 3D model.** The model puts the perfboard next to the bleeder, about 200 mm from the ESP32, and runs the gate wires straight to the ESP32. Putting 3.3 V and 5 V parts on the 126 V board also means one solder bridge could put bank voltage on a GPIO. Consider a separate small low-voltage perfboard right at the ESP32 for R3–R6. The wiring stays the same; only the PB pads move.
6. **Long 10 kΩ signal lines near a 372 A pulse.** W9/W13 form a high-impedance line. A spike can look like a rising edge and cut the shot early. The 90° crossing and twisting help. Leave room for 100 pF to 1 nF from GPIO27 to GND at the ESP32 (1 nF × 10 kΩ = 10 µs ≈ 0.2 mm of slug travel) and scope the line on the first low-voltage shots.
7. **Check the gate driver input against 3.3 V.** GPIO26 drives the optocoupler LED at 3.3 V, not 5 V. Confirm the series resistor on the gate driver gives the opto its rated LED current (typically 7 to 16 mA) from 3.3 V while staying under about 20 mA per ESP32 pin. The gate driver schematic is not in the repo yet, so this sheet cannot check it.
8. **The GPIO choices themselves are fine.** GPIO25, 26 and 27 are not strapping pins (0, 2, 5, 12, 15) or flash pins (6 to 11). They are ADC2 pins, but used as digital pins, so Wi-Fi does not affect them. GPIO34 is input-only and on ADC1, so it keeps working with Wi-Fi on. Avoid GPIO12 in particular if pins move: pulled high at boot it sets the flash voltage wrong and the board won't start.
9. **Battery bank auto-off.** Some USB banks switch off below about 50 to 100 mA. This load (ESP32 plus about 49 mA of IR LEDs plus the DC-DC) is probably above that, but test it: if the bank cuts out, TRIG floats (flag 1).
