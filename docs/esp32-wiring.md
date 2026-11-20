# ESP32 wiring (single stage)

![ESP32 wiring diagram](figures/esp32-wiring.png)

Source: [`figures/src/make_esp32_wiring.py`](figures/src/make_esp32_wiring.py). The script holds the wiring as data and checks it before drawing: every connection in the design list is present, no two supply or signal nets are joined, the pull-ups sit on 3V3, the 126 V net reaches only the divider, each ESP32 pin carries one wire, and no GPIO is a strapping, flash or input-only pin used the wrong way. Render with `python3 docs/figures/src/make_esp32_wiring.py --md && node docs/figures/src/render.js 2 docs/figures/esp32-wiring.png esp32-wiring.svg 1760 1520`.

**Board:** Elegoo ESP32 dev board, pins printed with D-numbers (D34, D27 ...). It is drawn as the common 30-pin layout (15 pins per side, one side ending D13, GND, VIN and the other D15, GND, 3V3). If yours has 19 pins per side, the GPIO numbers still hold but the positions differ: go by the printed label.

**Where things sit:** the divider perfboard (built) carries only the divider. The four optical-gate resistors (2 × 150 Ω, 2 × 10 kΩ) go on the gate driver PCB (built), on the ESP32 side of the isolation slot, next to J1. So every gate housing wire runs to the gate driver PCB, and the ESP32 needs one extra wire (W3, 3.3 V) because J1 carries only 5 V, GND and TRIG.

Firmware is not written yet. GPIO numbers are the current suggestion except GPIO34.

## Pins

| Pin (silkscreen) | GPIO | Direction | Connects to | Voltage level | Notes |
|---|---|---|---|---|---|
| D34 | GPIO34 | in (ADC1) | W1 ← divider TAP (DIV-J2 pin 1) | 0–2.16 V (126 V bank) | Input-only pin, ADC1: works with Wi-Fi on. Bank V = pin V × 58.3. |
| D27 | GPIO27 | in (interrupt) | W7 ← gate 1 SIG on the gate driver PCB (10 kΩ pull-up to 3V3) | 0.2 V clear / 3.3 V blocked | Rising edge = beam broken = turn the IGBTs off. |
| D25 | GPIO25 | in | W8 ← gate 2 SIG on the gate driver PCB (10 kΩ pull-up to 3V3) | 0.2 V clear / 3.3 V blocked | Chronograph. Clashes with the bench sim's arm button (see flags). |
| D26 | GPIO26 | out | W6 → gate driver J1 pin 3 TRIG | 0 / 3.3 V | HIGH = IGBTs on (confirm). Floats during boot: needs a 10 kΩ pull-down. |
| VIN | – | power out | W4 → gate driver J1 pin 1 (5 V) | ≈ 4.7–5 V from USB | Feeds the gate driver logic and, on the PCB, both 150 Ω LED resistors. |
| 3V3 | – | power out | W3 → gate driver PCB 3V3 in (new pad) | 3.3 V | Only for the two 10 kΩ pull-ups. Never join it to J1's 5 V. |
| GND (by VIN) | – | ground | W5 → gate driver J1 pin 2 | 0 V = bank − | Also carries the IR LED and phototransistor returns (≈ 50 mA). |
| GND (by 3V3) | – | ground | W2 → divider GND (DIV-J2 pin 2) → W18 → bank − | 0 V = bank − | This wire ties the ESP32 to the bank's negative. |
| micro-USB | – | power in | battery bank's USB cable | 5 V | Battery bank only; no laptop while the bank is connected. |

## Wires

The team's colours for the eight ESP32 wires: red = D25, orange = D27, yellow = 3V3, blue = GND, purple = GND, black = 5 V (VIN). Blue is the GND by VIN that goes to J1 pin 2; purple is the GND by 3V3 that goes to the divider. The D34 (bank voltage) and D26 (TRIG) wires have no colour yet. The housing and bleeder wires stay split gold lamp wire: ribbed conductor for GND returns, smooth for the rest. Tag both ends of every wire with its W number. On the ESP32 and J1 pins each wire is soldered to one female header socket and heat-shrunk.

| Wire | From | To | Conductor | Carries |
|---|---|---|---|---|
| W1 | ESP32 D34 · GPIO34 | divider TAP (DIV-J2 pin 1) | not chosen yet | bank-voltage reading, 0–2.16 V |
| W2 | ESP32 GND (right row, by 3V3) | divider GND (DIV-J2 pin 2) | purple | the ground tie to bank − |
| W3 | ESP32 3V3 | gate driver PCB 3V3 in (new) | yellow | 3.3 V for the two 10 kΩ pull-ups |
| W4 | ESP32 VIN | gate driver J1 pin 1 (5 V) | black | gate driver logic 5 V and both IR LEDs |
| W5 | ESP32 GND (left row, by VIN) | gate driver J1 pin 2 (GND) | blue | gate driver ESP32-side GND, LED and PT returns |
| W6 | ESP32 D26 · GPIO26 | gate driver J1 pin 3 (TRIG) | not chosen yet | HIGH = IGBTs on (confirm on the gate driver) |
| W7 | ESP32 D27 · GPIO27 | gate driver PCB gate 1 SIG out (new) | orange | cut-off interrupt, rising edge |
| W8 | ESP32 D25 · GPIO25 | gate driver PCB gate 2 SIG out (new) | red | chronograph input |
| W9 | gate driver PCB 1: LED + (after 150 Ω) | gate 1 housing: LED anode (long leg) | smooth | gate 1: IR LED anode, ≈ 24 mA |
| W10 | gate driver PCB 1: LED − (GND) | gate 1 housing: LED cathode | ribbed (−) | gate 1: IR LED cathode to GND |
| W11 | gate driver PCB 1: SIG (10 kΩ to 3V3) | gate 1 housing: PT collector | smooth | gate 1: phototransistor collector |
| W12 | gate driver PCB 1: PT E (GND) | gate 1 housing: PT emitter | ribbed (−) | gate 1: phototransistor emitter to GND |
| W13 | gate driver PCB 2: LED + (after 150 Ω) | gate 2 housing: LED anode (long leg) | smooth | gate 2: IR LED anode, ≈ 24 mA |
| W14 | gate driver PCB 2: LED − (GND) | gate 2 housing: LED cathode | ribbed (−) | gate 2: IR LED cathode to GND |
| W15 | gate driver PCB 2: SIG (10 kΩ to 3V3) | gate 2 housing: PT collector | smooth | gate 2: phototransistor collector |
| W16 | gate driver PCB 2: PT E (GND) | gate 2 housing: PT emitter | ribbed (−) | gate 2: phototransistor emitter to GND |
| W17 | bleeder + tab | divider bank + (DIV-J1 pin 1) | smooth + red tape | bank + from the bleeder tab (HV) |
| W18 | bleeder − tab | divider bank − (DIV-J1 pin 2) | ribbed (−) | bank − from the bleeder tab |
| USB | battery bank USB port | ESP32 micro-USB | the bank's own cable | 5 V power |

## Adding the optical-gate parts to the gate driver PCB

- **ESP32 side of the slot only** (the J1 side). The other side floats at the IGBT emitter, which swings by 126 V. A part straddling the slot defeats the isolation.
- RL1 and RL2 (150 Ω) go from J1 pin 1 (5 V) to each LED + pad. RP1 and RP2 (10 kΩ) go from a new **3V3 in** pad to each SIG pad. The LED −, PT E returns go to J1 pin 2 (GND).
- **Pull-ups to 3V3, never to J1's 5 V.** A 10 kΩ pull-up to 5 V puts 5 V on GPIO27 and GPIO25 every time a beam is blocked, which damages the ESP32 over time.
- New connections on the board: 3V3 in, two SIG outputs, and 8 housing wires (11 total). If there is no free area on the PCB, a small piece of perfboard glued beside J1 is the same circuit.

## Flags before wiring

0. **Black is the 5 V wire.** Almost every reference, kit and teammate reads black as ground. The likely mistake is someone pushing the black socket onto a GND pin or J1 pin 2. That shorts the battery bank's 5 V straight to ground through the board: the bank cuts out (and TRIG floats, flag 1) or the board's power diode burns. Swapping black onto a GND wire and using a spare colour for 5 V removes that trap. If the team keeps black = 5 V, wrap red tape on both ends of it.
1. **TRIG floats while the ESP32 boots, resets, is being flashed, or if W6's socket falls off.** A floating optocoupler input can pick up enough noise to turn the IGBTs on with the bank charged. If the built board has no TRIG-to-GND resistor on the ESP32 side, solder 10 kΩ between J1 pin 3 and pin 2 while you are adding the gate parts.
2. **Confirm J1's pin order** against the built board (this sheet: pin 1 = 5 V, pin 2 = GND, pin 3 = TRIG) and that TRIG HIGH means IGBTs on. Check with a meter on J2 (gate to emitter) with the bank disconnected: about +15 V with TRIG high, about 0 V with it low.
3. **The pin map conflicts with the bench sims.** `simulation/bench_sims` says "pins match the gun" but uses GPIO18 = trigger, GPIO26 = gate 2, GPIO25 = arm button. This sheet uses GPIO26 = TRIG and GPIO25 = gate 2. Pick one before anyone wires or flashes; changing the drawing is one line per pin in the script.
4. **No Fire or arm input.** The gun needs at least a Fire button, ideally behind an arm switch. GPIO18, 19, 21, 22 and 23 are free and safe.
5. **Noise on the gate signal lines.** The SIG nodes now sit on the gate driver PCB, close to the IGBTs and the 372 A loop, and run to the ESP32 through 10 kΩ. A spike can look like a beam break and cut the shot early. Twist each housing's four wires, cross the pulse wires at 90°, and leave room for 100 pF to 1 nF from GPIO27 to GND at the ESP32 (1 nF × 10 kΩ = 10 µs, about 0.2 mm of slug travel).
6. **Check the opto input against 3.3 V.** GPIO26 drives the gate driver's optocoupler LED at 3.3 V. Send the opto part number and its series resistor value and I'll check it gets its rated current (typically 7 to 16 mA) without exceeding about 20 mA per ESP32 pin.
7. **The GPIO choices themselves are fine.** GPIO25, 26 and 27 are not strapping pins (0, 2, 5, 12, 15) or flash pins (6 to 11). They are ADC2 pins, but used as digital pins, so Wi-Fi does not affect them. GPIO34 is input-only and on ADC1, so it keeps working with Wi-Fi on. Avoid GPIO12 if pins move: pulled high at boot it stops the board starting.
8. **Battery bank auto-off.** Some USB banks switch off below about 50 to 100 mA. This load (ESP32, about 49 mA of IR LEDs, the DC-DC) is probably above that, but test it: if the bank cuts out, TRIG floats (flag 1).
