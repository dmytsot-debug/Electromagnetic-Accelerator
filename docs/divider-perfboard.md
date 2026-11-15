# Bank-voltage divider: perfboard build

![Divider perfboard: top view and mirrored underside view](figures/divider-perfboard.png)

Source: [`figures/src/make_divider_perfboard.py`](figures/src/make_divider_perfboard.py). Running it checks the layout against the netlist before it writes the drawing: all three nets connect, no pad belongs to two nets, every bank + pad is at least 4 hole pitches (3 empty holes) from any TAP or GND pad, no part body covers another part's hole, and the reserved area holds no copper. Render with `node docs/figures/src/render.js 2 docs/figures/divider-perfboard.png divider-perfboard.svg 1180 810`.

## Netlist

| Net | Pins | Holes (top view) |
|---|---|---|
| BANK + (126 V) | J1 pin 1, R1 left | B2, B3, B4 |
| TAP (≤ 2.2 V) | R1 right, R2 top, C1, J2 pin 1 | G2–G4, G4–L4 |
| GND = bank − | J1 pin 2, R2 bottom, C1, J2 pin 2 | B6–B8, B8–L8, I6–I8, L6–L8 |

Board: single-sided perfboard with one pad per hole, cut to 13 × 13 holes (33 × 33 mm). Hole names are as seen from the top: columns A–M left to right, rows 1–13 top to bottom. Rows 10–13 are reserved for the optical-gate resistors (2 × 150 Ω, 2 × 10 kΩ), which the 3D model also puts on this board. They can use row 8 as their GND.

**One exception to the 3-hole rule:** inside J1, bank + (B4) and bank − (B6) are 5.08 mm apart because the terminal fixes its own pin pitch. That is 8× the IPC-2221 external clearance for 126 V (0.6 mm), so it is safe. If you want the rule to hold everywhere, use a 3-way 5.08 mm block for J1 and leave the middle screw empty. That puts 10.16 mm between the pins.

## Build order

1. Cut the board to 13 × 13 holes. Mark the top side, and mark column A and row 1 on both sides with a marker so the mirrored underside view is easy to follow.
2. Measure R1 and R2 before fitting them. Colour bands vary by maker, so trust the meter.
3. **R2 (8.2 kΩ)**: lay it flat along column G, leads in G4 and G8. On the underside, bend the G4 lead right along row 4 to L4 (T3) and the G8 lead right along row 8 to L8 (T4). Don't solder yet, and don't trim.
4. **R1 (470 kΩ)**: lay it flat along row 2, leads in B2 and G2. Underside: bend the G2 lead down column G to G4 (T2), against R2's lead. Bend the B2 lead down column B to B4 (T1). Leave it pointing at the hole where J1's pin will come through.
5. **C1 (1 nF)**: stand it upright, leads in I4 and I6. Underside: the I4 lead lies on T3. Bend the I6 lead down to I8 (T6).
6. **J1 and J2**: push them in with the wire entries facing outward, J1 at B4/B6 facing left and J2 at L4/L6 facing right. Hold them flat with tape.
7. Solder the pin joints: B2, B4, B6, G2, G4, G8, I4, I6, L4, L6. Each bent lead goes into the joint where it ends.
8. Lay the bare offcut wires and solder them: **T7** B6 → B8 → G8 (about 20 mm, an R1 offcut) and **T5** L8 → L6. Solder T4, T6 and T7 where they meet on row 8: G8, I8, L8.
9. Trim every lead flush with its joint, and trim the bank + leads first. Run a blade or a fine brush between neighbouring pads along rows 4 and 8 and columns B, G, I and L to clear solder bridges.
10. Check against the underside drawing: grey dots and traces, nothing else. Nothing should be soldered inside the red HV area except B2, B3 and B4.

## Checks before connecting it to the bank

With the board on its own and the meter on resistance:

| Between | Expect | Fail means |
|---|---|---|
| J1 bank + screw ↔ J2 TAP screw | 470 kΩ (465–475 kΩ at 1 %) | open R1 joint, or wrong part |
| J2 TAP ↔ J2 GND | **8.2 kΩ** (8.12–8.28 kΩ) | C1 or R2 shorted, or a bridge on row 4/row 8 |
| J1 bank + ↔ J1 bank − | 478 kΩ (473–483 kΩ) | anything near 0 is a bank short: stop |
| J1 bank − ↔ J2 GND | < 1 Ω | T7/T4/T5 open |
| J2 TAP ↔ R1/R2 lead at G4 | < 1 Ω | T3 open |
| Each screw ↔ its own pad | < 1 Ω | terminal pin not soldered |

On its own the board reads **8.2 kΩ** TAP to GND, not 8.06 kΩ. R1's top end is floating, so it adds nothing in parallel, and C1 is open at DC. The 8.06 kΩ figure (8.2 kΩ ∥ 471 kΩ) only shows up once the 18 AWG wires are on the bleeder's tabs: then the bleeder's 1 kΩ connects bank + to bank −. Measure that at the ESP32 end of the TAP and GND wires before the header sockets go on. While the bleeder is wired, bank + to TAP reads about 9 kΩ, so don't repeat the 470 kΩ check then.

Last check before the first charge: bank at 0 V, connect everything, power the ESP32 from the battery bank (never a laptop), and confirm GPIO34 reads about 0 V. Then charge to a low voltage, such as 20 V, and confirm the pin reads 20 / 58.3 = 0.34 V before you go to 126 V.
